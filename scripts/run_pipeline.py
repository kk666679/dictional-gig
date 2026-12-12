from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from aml_engine.core.config import get_config
from aml_engine.database.connection import session_scope
from aml_engine.database.init import init_db
from aml_engine.database.models import (
    AuditLogModel,
    CompanyModel,
    DetectionFindingModel,
    InvestigationCaseModel,
    RiskAssessmentModel,
    TransactionModel,
)
from aml_engine.analysis.mule_analysis import compute_mule_indicators
from aml_engine.analysis.structuring_analysis import detect_structuring
from aml_engine.analysis.layering_analysis import detect_layering_chains
from aml_engine.risk.combination import detect_combinations
from aml_engine.observability.metrics import FINDINGS_TOTAL, CASES_CREATED_TOTAL
from aml_engine.entities.transaction import Transaction as Txn
from aml_engine.detection.canonical import DEFAULT_RULE_ORDER, evaluate_transaction


def _load_rule_config() -> dict:
    import yaml
    cfg = get_config()
    path = cfg.base_dir / "configs" / "detection_rules.yaml"
    if not path.exists():
        return {"rules": {}}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return data.get("rules", data)


def _enabled_rules() -> set[str]:
    rules = _load_rule_config()
    enabled = set()
    for rule_id in DEFAULT_RULE_ORDER:
        spec = rules.get(rule_id)
        if isinstance(spec, dict):
            if spec.get("enabled", True):
                enabled.add(rule_id)
        else:
            enabled.add(rule_id)
    return enabled


def _load_weights_thresholds():
    import yaml
    cfg = get_config()
    weights = {
        "AML-001": 0.30, "AML-002": 0.20, "AML-003": 0.15,
        "AML-004": 0.10, "AML-005": 0.15, "AML-006": 0.10,
        "AML-007": 0.20, "AML-008": 0.15, "AML-009": 0.15, "AML-010": 0.20, "AML-011": 0.10,
    }
    thresholds = {"low": 0.30, "medium": 0.55, "high": 0.75}
    p = Path(cfg.risk.weights_file)
    if not p.is_absolute():
        p = cfg.base_dir / p
    if p.exists():
        data = yaml.safe_load(p.read_text(encoding='utf-8')) or {}
        weights.update({k: float(v) for k, v in (data.get('factors') or {}).items()})
        thresholds.update({k: float(v) for k, v in (data.get('thresholds') or {}).items()})
    return weights, thresholds


WEIGHTS, THRESHOLDS = _load_weights_thresholds()


def _classify(score: float) -> str:
    if score >= THRESHOLDS["high"]:
        return "HIGH"
    if score >= THRESHOLDS["medium"]:
        return "MEDIUM"
    if score >= THRESHOLDS["low"]:
        return "LOW"
    return "MINIMAL"


def main(seed_if_empty: bool = True) -> None:
    init_db()
    cfg = get_config()
    out_dir = Path(cfg.reporting.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    enabled_rules = _enabled_rules()
    entity_hits_count = 0

    with session_scope() as s:
        companies = {c.company_id: c for c in s.scalars(select_companies()).all()}  # type: ignore
        txns = s.scalars(select_txns()).all()  # type: ignore
        if not txns and seed_if_empty:
            from scripts.seed import main as seed_main
            seed_main()
            companies = {c.company_id: c for c in s.scalars(select_companies()).all()}
            txns = s.scalars(select_txns()).all()

        # clear derived tables
        s.query(DetectionFindingModel).delete()
        s.query(RiskAssessmentModel).delete()
        s.query(InvestigationCaseModel).delete()
        s.query(AuditLogModel).delete()

        recent_counts: dict[str, int] = defaultdict(int)
        entity_hits: dict[str, list[dict]] = defaultdict(list)

        # precompute advanced indicators
        tx_objs = [Txn(
            transaction_id=t.transaction_id, source_account=t.source_account, destination_account=t.destination_account,
            amount=t.amount, currency=t.currency, transaction_time=t.transaction_time, payment_channel=t.payment_channel,
            transaction_reference=t.transaction_reference, merchant_id=t.merchant_id, transaction_purpose=t.transaction_purpose,
        ) for t in txns]
        mule_inds = {m["account_id"]: m for m in compute_mule_indicators(tx_objs)}
        struct_hits = detect_structuring(tx_objs)
        struct_by_acct = defaultdict(list)
        for h in struct_hits:
            struct_by_acct[h["account_id"]].append(h)
        layer_chains = detect_layering_chains(tx_objs)

        for txn in txns:
            txn_obj = Txn(
                transaction_id=txn.transaction_id, source_account=txn.source_account, destination_account=txn.destination_account,
                amount=txn.amount, currency=txn.currency, transaction_time=txn.transaction_time, payment_channel=txn.payment_channel,
                transaction_reference=txn.transaction_reference, merchant_id=txn.merchant_id, transaction_purpose=txn.transaction_purpose,
            )
            results = evaluate_transaction(
                txn_obj,
                companies=companies,
                recent_counts=recent_counts,
                mule_by_account=mule_inds,
                struct_by_account=struct_by_acct,
                layer_chains=layer_chains,
                enabled_rules=enabled_rules,
            )

            for r in results:
                finding = DetectionFindingModel(
                    rule_id=r["rule_id"],
                    transaction_id=txn.transaction_id,
                    entity_id=txn.destination_account if txn.destination_account in companies else txn.source_account,
                    status=r["status"],
                    evidence=r["evidence"],
                )
                s.add(finding)
                try:
                    FINDINGS_TOTAL.labels(r["rule_id"]).inc()
                except Exception:
                    pass
                if r["status"] == "REVIEW_REQUIRED":
                    ent = txn.destination_account if txn.destination_account in companies else txn.source_account
                    entity_hits[ent].append(r)

        # Risk scoring per entity
        case_id = None
        for entity_id, hits in entity_hits.items():
            distinct = {}
            for h in hits:
                distinct.setdefault(h["rule_id"], h)
            base = min(1.0, sum(WEIGHTS.get(r, 0.0) for r in distinct))
            combos = detect_combinations(set(distinct.keys()))
            bonus = sum(c["bonus"] for c in combos)
            score = min(1.0, base + bonus)
            classification = _classify(score)
            explanation = {
                "rule_hits": [{"rule_id": r, "weight": WEIGHTS.get(r, 0.0), "evidence": distinct[r]["evidence"]} for r in distinct],
                "combinations": combos,
                "summary": f"Score {score:.2f} from {len(hits)} finding(s) ({len(combos)} combination(s)).",
                "disclaimer": "Review priority only; not a legal determination.",
            }
            s.add(RiskAssessmentModel(entity_id=entity_id, score=score, classification=classification, explanation=explanation))

            if classification in ("HIGH", "MEDIUM"):
                case_id = f"CASE-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{entity_id[-6:]}"
                exists = s.get(InvestigationCaseModel, case_id)
                if not exists:
                    s.add(InvestigationCaseModel(case_id=case_id, entity_id=entity_id, status="OPEN", notes="Auto-created by pipeline."))
                    s.add(AuditLogModel(case_id=case_id, action="CASE_CREATED", actor="pipeline", detail={"entity_id": entity_id, "classification": classification}))
                    try:
                        CASES_CREATED_TOTAL.inc()
                    except Exception:
                        pass

                rule_ids = sorted(distinct.keys())
                typology = "illegal_online_gambling_front / mule_pass_through" if "AML-001" in distinct or "AML-005" in distinct else "suspicious_fund_flow"
                control_gaps = []
                if "AML-001" in distinct: control_gaps.append("Counterparty exposure to suspected gambling entity was observable but requires timely escalation.")
                if "AML-002" in distinct or "AML-004" in distinct: control_gaps.append("Declared business/purpose did not match observed transaction behavior (possible front/disguise).")
                if "AML-003" in distinct: control_gaps.append("Shared ownership linkage indicates fragmented entity view risk across accounts.")
                if "AML-005" in distinct: control_gaps.append("Rapid pass-through/velocity suggests monitoring acted late relative to fund movement.")
                if "AML-006" in distinct: control_gaps.append("Documentation gaps limit confident CDD/EDD and reporting decisions.")
                report = {
                    "case_id": case_id,
                    "entity_id": entity_id,
                    "classification": classification,
                    "score": score,
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                    "suspected_typology": typology,
                    "rule_ids": rule_ids,
                    "explanation": explanation,
                    "why_bank_controls_missed_or_flagged": control_gaps or ["Controls flagged the pattern; human review required."],
                    "cdd_gaps": ["Source of funds / beneficial ownership not fully evidenced in transaction record."] if "AML-006" in distinct else [],
                    "actions_taken": [],
                    "reporting_timeline": {"detected_at": datetime.now(timezone.utc).isoformat(), "triaged_at": None, "str_drafted_at": datetime.now(timezone.utc).isoformat(), "str_filed_at": None},
                    "officer_determination": None,
                    "officer_rationale": None,
                    "disclaimer": "This draft is for compliance review only. It is not a legal determination of guilt or wrongdoing.",
                }
                (out_dir / f"{case_id}.json").write_text(json.dumps(report, indent=2))

        # best-effort HIGH webhook
        try:
            from aml_engine.notifications.webhook import notify_high
            for entity_id, hits in entity_hits.items():
                distinct = {h["rule_id"] for h in hits}
                score = min(1.0, sum(WEIGHTS.get(r, 0.0) for r in distinct))
                if _classify(score) == "HIGH":
                    notify_high(entity_id, score, sorted(distinct))
        except Exception:
            pass

        entity_hits_count = len(entity_hits)

    print(f"Pipeline complete. Entities scored: {entity_hits_count}. Report dir: {out_dir}")


def select_companies():
    from sqlalchemy import select
    return select(CompanyModel)


def select_txns():
    from sqlalchemy import select
    return select(TransactionModel).order_by(TransactionModel.transaction_time)


if __name__ == "__main__":
    main()
