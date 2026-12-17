from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from aml_engine.entities.transaction import Transaction


@dataclass
class RuleResult:
    rule_id: str
    status: str
    evidence: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {"rule_id": self.rule_id, "status": self.status, "evidence": self.evidence}


def _company(entities: dict[str, Any], account: str | None):
    if not account:
        return None
    return entities.get(account)


def evaluate_aml_001(txn: Transaction, companies: dict[str, Any], **_: Any) -> RuleResult:
    dest = _company(companies, txn.destination_account)
    if dest and bool(getattr(dest, "suspected_gambling_link", False)):
        return RuleResult("AML-001", "REVIEW_REQUIRED", {"destination": getattr(dest, "company_id", txn.destination_account), "reason": "suspected gambling link"})
    return RuleResult("AML-001", "NO_FINDING", {"destination": txn.destination_account})


def evaluate_aml_002(txn: Transaction, companies: dict[str, Any], **_: Any) -> RuleResult:
    dest = _company(companies, txn.destination_account)
    purpose = (txn.transaction_purpose or "").lower().strip()
    biz = ((getattr(dest, "business_type", "") if dest else "") or "").lower()
    mismatch = bool(purpose and biz and (
        (purpose in ("invoice", "top up") and biz in ("groceries", "supermarket"))
        or (purpose == "groceries" and biz in ("gaming",))
        or (purpose == "invoice" and biz in ("gaming",))
    ))
    return RuleResult("AML-002", "REVIEW_REQUIRED" if mismatch else "NO_FINDING", {"declared_business": biz or None, "payment_purpose": purpose or None})


def evaluate_aml_003(txn: Transaction, companies: dict[str, Any], **_: Any) -> RuleResult:
    dest = _company(companies, txn.destination_account)
    src = _company(companies, txn.source_account)
    shared = False
    owner = (getattr(dest, "owner_id", None) if dest else None) or (getattr(src, "owner_id", None) if src else None)
    if owner:
        for c in companies.values():
            if getattr(c, "owner_id", None) == owner and bool(getattr(c, "suspected_gambling_link", False)) and getattr(c, "company_id", None) != (getattr(dest, "company_id", None) if dest else None):
                shared = True
                break
    return RuleResult("AML-003", "REVIEW_REQUIRED" if shared else "NO_FINDING", {"owner_id": owner, "shared_with_suspected": shared})


def evaluate_aml_004(txn: Transaction, companies: dict[str, Any], **_: Any) -> RuleResult:
    src = _company(companies, txn.source_account)
    purpose = (txn.transaction_purpose or "").lower().strip()
    inconsistent = bool(src and bool(getattr(src, "suspected_gambling_link", False)) and purpose in ("groceries", "salary"))
    return RuleResult("AML-004", "REVIEW_REQUIRED" if inconsistent else "NO_FINDING", {"purpose": purpose, "source_suspected": bool(src and getattr(src, "suspected_gambling_link", False))})


def evaluate_aml_005(txn: Transaction, companies: dict[str, Any], recent_counts: dict[str, int] | None = None, **_: Any) -> RuleResult:
    recent_counts = recent_counts if recent_counts is not None else {}
    key = txn.destination_account
    recent_counts[key] = int(recent_counts.get(key, 0)) + 1
    return RuleResult(
        "AML-005",
        "REVIEW_REQUIRED" if recent_counts[key] >= 10 else "NO_FINDING",
        {"destination_account": key, "recent_count": recent_counts[key], "amount": float(txn.amount)},
    )


def evaluate_aml_006(txn: Transaction, companies: dict[str, Any], **_: Any) -> RuleResult:
    missing = [f for f in ("transaction_reference", "transaction_purpose") if not getattr(txn, f)]
    return RuleResult("AML-006", "REVIEW_REQUIRED" if missing else "NO_FINDING", {"missing_fields": missing})


def evaluate_aml_007(txn: Transaction, companies: dict[str, Any], mule_by_account: dict[str, dict[str, Any]] | None = None, **_: Any) -> RuleResult:
    mule_by_account = mule_by_account or {}
    for acct in (txn.source_account, txn.destination_account):
        ind = mule_by_account.get(acct)
        if ind and float(ind.get("mule_score", 0)) >= 0.6:
            return RuleResult("AML-007", "REVIEW_REQUIRED", ind)
    return RuleResult("AML-007", "NO_FINDING", {})


def evaluate_aml_008(txn: Transaction, companies: dict[str, Any], struct_by_account: dict[str, list[dict[str, Any]]] | None = None, **_: Any) -> RuleResult:
    struct_by_account = struct_by_account or {}
    sh = struct_by_account.get(txn.source_account, [])
    if sh:
        ev = {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in sh[0].items()}
        return RuleResult("AML-008", "REVIEW_REQUIRED", ev)
    return RuleResult("AML-008", "NO_FINDING", {})


def evaluate_aml_009(txn: Transaction, companies: dict[str, Any], struct_by_account: dict[str, list[dict[str, Any]]] | None = None, **_: Any) -> RuleResult:
    struct_by_account = struct_by_account or {}
    dest = _company(companies, txn.destination_account)
    mismatch = False
    if dest:
        purpose = (txn.transaction_purpose or "").lower().strip()
        biz = ((getattr(dest, "business_type", "") or "")).lower()
        mismatch = bool(purpose and biz and purpose in ("invoice", "top up") and biz in ("groceries", "gaming"))
    no_registry = bool(txn.merchant_id and txn.merchant_id not in {getattr(c, "merchant_id", None) for c in companies.values() if getattr(c, "merchant_id", None)})
    shell_hits = sum([mismatch, no_registry, txn.destination_account in {"C-GAMB-001"} and bool(struct_by_account.get(txn.source_account))])
    return RuleResult("AML-009", "REVIEW_REQUIRED" if shell_hits >= 2 else "NO_FINDING", {"mismatch": mismatch, "not_in_merchant_registry": no_registry, "hit_count": shell_hits})


def evaluate_aml_010(txn: Transaction, companies: dict[str, Any], layer_chains: list[dict[str, Any]] | None = None, **_: Any) -> RuleResult:
    layer_chains = layer_chains or []
    involved = [c for c in layer_chains if txn.source_account in c.get("path", []) or txn.destination_account in c.get("path", [])]
    if involved:
        c0 = involved[0]
        return RuleResult("AML-010", "REVIEW_REQUIRED", {"path": c0.get("path"), "amount": c0.get("amount"), "duration_hours": c0.get("duration_hours"), "hops": c0.get("hops")})
    return RuleResult("AML-010", "NO_FINDING", {})


def evaluate_aml_011(txn: Transaction, companies: dict[str, Any], **_: Any) -> RuleResult:
    is_inter = any(txn.source_account.startswith(p) for p in ("PAY-", "PSP-", "AGG-"))
    if is_inter:
        vague = not txn.transaction_reference or len(txn.transaction_reference) < 6
        round_settlement = float(txn.amount) % 1000 == 0
        return RuleResult("AML-011", "REVIEW_REQUIRED" if (vague or round_settlement) else "NO_FINDING", {"intermediary": txn.source_account, "round_settlement": round_settlement, "reference": txn.transaction_reference})
    return RuleResult("AML-011", "NO_FINDING", {})


RULE_EVALUATORS = {
    "AML-001": evaluate_aml_001,
    "AML-002": evaluate_aml_002,
    "AML-003": evaluate_aml_003,
    "AML-004": evaluate_aml_004,
    "AML-005": evaluate_aml_005,
    "AML-006": evaluate_aml_006,
    "AML-007": evaluate_aml_007,
    "AML-008": evaluate_aml_008,
    "AML-009": evaluate_aml_009,
    "AML-010": evaluate_aml_010,
    "AML-011": evaluate_aml_011,
}

DEFAULT_RULE_ORDER = ["AML-001", "AML-002", "AML-003", "AML-004", "AML-005", "AML-006", "AML-007", "AML-008", "AML-009", "AML-010", "AML-011"]


def evaluate_transaction(txn: Transaction, *, companies: dict[str, Any], recent_counts: dict[str, int], mule_by_account: dict[str, dict[str, Any]], struct_by_account: dict[str, list[dict[str, Any]]], layer_chains: list[dict[str, Any]], enabled_rules: set[str] | None = None) -> list[dict[str, Any]]:
    enabled = enabled_rules or set(DEFAULT_RULE_ORDER)
    out: list[dict[str, Any]] = []
    for rule_id in DEFAULT_RULE_ORDER:
        if rule_id not in enabled:
            continue
        fn = RULE_EVALUATORS[rule_id]
        res = fn(txn, companies=companies, recent_counts=recent_counts, mule_by_account=mule_by_account, struct_by_account=struct_by_account, layer_chains=layer_chains)
        out.append(res.to_dict())
    return out
