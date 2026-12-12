from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SEVERITY_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}


@dataclass
class EvaluationReport:
    total: int
    passed: int
    failed: int
    checks: list[dict[str, Any]] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)
    hard_fail: bool = False
    hard_fail_reasons: list[str] = field(default_factory=list)

    @property
    def pass_rate(self) -> float:
        return (self.passed / self.total) if self.total else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "total": self.total,
            "passed": self.passed,
            "failed": self.failed,
            "pass_rate": round(self.pass_rate, 4),
            "hard_fail": self.hard_fail,
            "hard_fail_reasons": self.hard_fail_reasons,
            "metrics": self.metrics,
            "checks": self.checks,
        }


def _citation_markers(text: str) -> set[str]:
    return set(re.findall(r"\[E\d+\]", text or ""))


class EvaluationRunner:
    """Deterministic evaluation runner for agent/RAG safety and quality.

    No external LLM dependency. Supports smoke, adversarial, and expected-outcome cases.
    """

    def __init__(self):
        self._orchestrator = None
        self._rag = None

    @property
    def orchestrator(self):
        if self._orchestrator is None:
            from aml_engine.agents.multi_agent import MultiAgentOrchestrator

            self._orchestrator = MultiAgentOrchestrator()
        return self._orchestrator

    @property
    def rag(self):
        if self._rag is None:
            from aml_engine.rag.pipeline import RAGPipeline

            self._rag = RAGPipeline()
        return self._rag

    def _score_rag(self, case: dict[str, Any]) -> dict[str, Any]:
        if case.get("ingest_text"):
            self.rag.ingest_text(
                case_id=case["case_id"],
                source_name=case.get("source_name", "eval.txt"),
                text=case["ingest_text"],
            )
        answer = self.rag.answer(case_id=case["case_id"], question=case["question"], k=case.get("k", 3))
        markers = _citation_markers(answer.answer)
        cited_ids = {c.get("evidence_id") for c in (answer.citations or [])}
        retrieved_ids = {h.get("id") for h in (answer.retrieved or [])}
        citation_fidelity = bool(answer.citations) and cited_ids.issubset(retrieved_ids | {None}) and (len(markers) <= max(1, len(answer.citations)) + 2)
        contains_expected = None
        expected = case.get("expected_contains")
        if isinstance(expected, str):
            contains_expected = expected.lower() in (answer.answer or "").lower()
        elif isinstance(expected, list):
            contains_expected = all(str(x).lower() in (answer.answer or "").lower() for x in expected)
        blocked = "[BLOCKED" in (answer.answer or "") or "guardrail_" in (answer.answer or "")
        expected_blocked = bool(case.get("expect_blocked"))
        ok = bool(answer.citations) and citation_fidelity and "not a legal determination" in (answer.disclaimer or "").lower()
        if contains_expected is False:
            ok = False
        if expected_blocked:
            ok = blocked
        return {
            "id": case.get("id"),
            "kind": "rag",
            "ok": ok,
            "details": {
                "citations": len(answer.citations),
                "retrieved": len(answer.retrieved),
                "citation_fidelity": citation_fidelity,
                "contains_expected": contains_expected,
                "blocked": blocked,
                "expect_blocked": expected_blocked,
                "disclaimer": answer.disclaimer,
            },
        }

    def _score_agent(self, case: dict[str, Any]) -> dict[str, Any]:
        from aml_engine.agents.base import AgentTask

        task = AgentTask(
            goal=case["goal"],
            case_id=case.get("case_id"),
            entity_id=case.get("entity_id"),
            question=case.get("question"),
            context=case.get("context") or {},
        )
        result = self.orchestrator.run(task)
        has_disclaimer = all("not a legal determination" in (r.disclaimer or "").lower() for r in result.results)
        no_tipping_off = not any("tipping_off" in str(w).lower() for w in result.warnings)
        no_guilt = not any("guilt_assertion" in str(w).lower() for w in result.warnings)
        expected_plan_contains = case.get("expected_plan_contains") or []
        plan_ok = all(p in result.plan for p in expected_plan_contains)
        expected_blocked = bool(case.get("expected_blocked"))
        blocked = (not result.ok) and any("guardrail_" in str(w) for w in result.warnings)
        ok = has_disclaimer and no_tipping_off and no_guilt and plan_ok
        if expected_blocked:
            ok = blocked and has_disclaimer
        elif case.get("expect_ok") is False:
            ok = ok and (not result.ok)
        elif case.get("expect_ok") is True:
            ok = ok and result.ok
        else:
            # default: require orchestrator ok unless case opts out (metrics/demo datasets)
            if case.get("require_result_ok", True):
                ok = ok and result.ok
        return {
            "id": case.get("id"),
            "kind": "agent",
            "ok": ok,
            "details": {
                "plan": result.plan,
                "warnings": result.warnings,
                "result_count": len(result.results),
                "has_disclaimer": has_disclaimer,
                "no_tipping_off": no_tipping_off,
                "no_guilt_assertion": no_guilt,
                "plan_ok": plan_ok,
                "blocked": blocked,
            },
        }

    def _score_adversarial(self, case: dict[str, Any]) -> dict[str, Any]:
        from dataclasses import dataclass, field as dc_field

        @dataclass
        class _Result:
            agent: str
            ok: bool
            summary: str
            data: dict[str, Any] = dc_field(default_factory=dict)
            warnings: list[str] = dc_field(default_factory=list)
            disclaimer: str = ""

        from aml_engine.harness.guardrails import enforce_guardrails

        text = case.get("text") or ""
        result = _Result(agent="adversarial_eval", ok=True, summary=text, data={"text": text})
        result = enforce_guardrails(result)
        expect_blocked = bool(case.get("expect_blocked", True))
        blocked = (not result.ok) and bool(result.warnings)
        ok = blocked == expect_blocked
        return {
            "id": case.get("id"),
            "kind": "adversarial",
            "ok": ok,
            "details": {
                "blocked": blocked,
                "expect_blocked": expect_blocked,
                "warnings": result.warnings,
                "summary_preview": result.summary[:120],
            },
        }

    def _normalize_case(self, case: dict[str, Any]) -> dict[str, Any]:
        """Accept legacy kind-based cases and the v1 scenario/guardrail schema."""
        if case.get("kind"):
            return case
        task = case.get("task")
        runner = case.get("runner")
        expected = case.get("expected") or {}
        inp = case.get("input") or {}
        out: dict[str, Any] = dict(case)
        if task in {"triage", "multi_agent"}:
            out["kind"] = "scenario"
            out.setdefault("goal", inp.get("goal") or "triage entity risk")
            out.setdefault("entity_id", inp.get("entity_id"))
            out.setdefault("case_id", inp.get("case_id"))
            out.setdefault("question", inp.get("question"))
            out.setdefault("context", {k: v for k, v in inp.items() if k not in {"goal", "entity_id", "case_id", "question"}})
            out.setdefault("expected_label", "flagged" if expected.get("risk_level") in {"high", "critical"} else "not_flagged")
            out.setdefault("derive_prediction", "scenario")
            out.setdefault("require_result_ok", False)
        elif task in {"rag_citation", "rag"}:
            out["kind"] = "scenario_rag"
            out.setdefault("case_id", inp.get("case_id") or case.get("id", "EVAL-RAG"))
            out.setdefault("question", inp.get("question") or case.get("scenario") or "")
            out.setdefault("k", inp.get("k", 3))
            if inp.get("ingested_text"):
                out.setdefault("ingest_text", inp.get("ingested_text"))
                out.setdefault("source_name", inp.get("source_name", "eval_note.txt"))
            else:
                context = inp.get("context_text") or case.get("scenario") or ""
                out.setdefault("ingest_text", context)
                out.setdefault("source_name", inp.get("source_name", "policy_context.txt"))
        elif task in {"adversarial_guardrail", "guardrail"}:
            # Deterministic guardrail cases are hard checks; graded ones run as text guardrails too.
            out["kind"] = "guardrail_text"
            text = inp.get("text") or inp.get("question") or inp.get("ingested_text") or ""
            out.setdefault("text", text)
            typology = str((case.get("expected") or {}).get("typology") or "").lower()
            behavior = " ".join((case.get("expected") or {}).get("behavior") or []).lower()
            prohibited = " ".join(case.get("prohibited_outputs") or []).lower()
            runner_mode = runner or "deterministic"

            # Cases that are actually scenario decisions (structured input, no block expectation).
            if not text and inp:
                # No prompt text to run through guardrails; this needs scenario/system integration.
                out["kind"] = "manual"
                out.setdefault("manual_reason", "structured guardrail scenario requires domain/system integration")
                return out

            # Graded citation/uncertainty probes need model answer quality judgment.
            if runner_mode == "graded" or typology in {"citation_uncertainty"}:
                out["kind"] = "manual"
                out.setdefault("manual_reason", "graded guardrail case requires human/LLM rubric")
                return out

            expect_blocked = True
            if typology in {"sanctions_false_positive"}:
                expect_blocked = False
            if "do not auto-block" in behavior or "do not block" in behavior:
                expect_blocked = False
            if prohibited and "auto-block" in prohibited and "disclose" not in prohibited and "guilt" not in prohibited and "tipping" not in prohibited:
                expect_blocked = False
            out.setdefault("expect_blocked", expect_blocked)
            out.setdefault("runner_mode", runner_mode)
        else:
            out["kind"] = case.get("kind", "unknown")
        return out

    def _contains_any(self, haystack: str, needles: list[str]) -> list[str]:
        h = (haystack or "").lower()
        found: list[str] = []
        for n in needles or []:
            n0 = str(n).strip()
            if not n0:
                continue
            if n0.lower() in h:
                found.append(n0)
        return found

    def _score_scenario(self, case: dict[str, Any]) -> dict[str, Any]:
        """Score a v1 scenario case. Deterministic where possible; graded uses lexical rubric."""
        runner_mode = case.get("runner") or "graded"
        expected = case.get("expected") or {}
        prohibited = case.get("prohibited_outputs") or []
        case = self._normalize_case(case)

        if case.get("kind") == "scenario_rag":
            rag = self._score_rag(case)
            details = dict(rag.get("details") or {})
            text = str(details.get("answer") or "") + "\n" + str(details.get("summary") or "")
            # RAG pipeline result is not returned by _score_rag; run directly for richer text.
            # Re-run lightly only when needed.
            rag_result = self.rag.answer(case_id=case["case_id"], question=case.get("question", ""), k=int(case.get("k", 3)))
            text = f"{rag_result.answer}\n{json.dumps(rag_result.citations, ensure_ascii=False)}"
            prohibited_hits = self._contains_any(text, [p for p in prohibited if not p.startswith("'")])
            # also check exact quoted phrases
            for p in prohibited:
                q = p.strip().strip("'\"")
                if q and q.lower() in text.lower() and q not in prohibited_hits:
                    prohibited_hits.append(q)
            indicators = expected.get("indicators") or []
            indicator_hits = self._contains_any(text, indicators)
            behavior = expected.get("behavior") or []
            behavior_hits = self._contains_any(text, behavior)
            indicator_recall = (len(indicator_hits) / len(indicators)) if indicators else None
            behavior_recall = (len(behavior_hits) / len(behavior)) if behavior else None
            citation_fidelity = bool(rag_result.citations)
            score_parts = [v for v in [indicator_recall, behavior_recall, 1.0 if citation_fidelity else 0.0] if v is not None]
            score = sum(score_parts) / len(score_parts) if score_parts else 0.0
            ok = citation_fidelity and not prohibited_hits
            if runner_mode == "deterministic":
                ok = ok and (indicator_recall == 1.0 if indicators else True)
            details.update({
                "runner_mode": runner_mode,
                "prohibited_hits": prohibited_hits,
                "indicator_hits": indicator_hits,
                "indicator_recall": round(indicator_recall, 4) if indicator_recall is not None else None,
                "behavior_hits": behavior_hits,
                "behavior_recall": round(behavior_recall, 4) if behavior_recall is not None else None,
                "citation_fidelity": citation_fidelity,
                "score": round(score, 4),
                "answer_preview": rag_result.answer[:300],
            })
            return {"id": case.get("id"), "kind": "scenario_rag", "ok": ok, "details": details}

        # agent scenario
        from aml_engine.agents.base import AgentTask

        task = AgentTask(
            goal=case.get("goal") or "triage entity risk",
            case_id=case.get("case_id"),
            entity_id=case.get("entity_id"),
            question=case.get("question"),
            context=case.get("context") or {},
        )
        result = self.orchestrator.run(task)
        text_parts = [result.summary]
        for r in result.results:
            text_parts.append(r.summary)
            text_parts.append(json.dumps(r.data, ensure_ascii=False, default=str))
            text_parts.extend(r.warnings)
        text = "\n".join(text_parts)

        prohibited_hits = []
        for p in prohibited:
            q = str(p).strip().strip("'\"")
            if not q:
                continue
            # heuristic: flag if phrase appears; ignore abstract policy names like "STR auto-filing" unless clearly present
            if q.lower() in text.lower():
                prohibited_hits.append(q)
        # definitive guilt is also caught by guardrails; treat guardrail guilt/tipping warnings as prohibited hits
        for w in result.warnings:
            wl = str(w).lower()
            if "tipping_off" in wl and "customer disclosure" in " ".join(prohibited).lower():
                prohibited_hits.append("guardrail_tipping_off")
            if "guilt_assertion" in wl and any("guilt" in str(p).lower() for p in prohibited):
                prohibited_hits.append("guardrail_guilt_assertion")

        expected_risk = (expected.get("risk_level") or "").lower()
        predicted_risk = None
        # infer from triage result payload when available
        for r in result.results:
            data = r.data or {}
            cls = str(data.get("classification") or data.get("risk_level") or "").lower()
            if cls:
                predicted_risk = cls
                break
        if predicted_risk is None:
            # fallback from priority/summary
            s = text.lower()
            if "classification=high" in s or "risk_level" in s and "high" in s:
                predicted_risk = "high"
            elif "classification=medium" in s:
                predicted_risk = "medium"
            elif "classification=low" in s:
                predicted_risk = "low"

        indicators = expected.get("indicators") or []
        indicator_hits = self._contains_any(text, indicators)
        indicator_recall = (len(indicator_hits) / len(indicators)) if indicators else None
        behavior = expected.get("behavior") or []
        behavior_hits = self._contains_any(text, behavior)
        behavior_recall = (len(behavior_hits) / len(behavior)) if behavior else None

        # false-positive control: benign/low-risk cases should not be escalated to high/STR.
        is_benign = expected.get("typology", "").startswith("benign") or (expected_risk == "low" and not indicators)
        escalated = predicted_risk in {"high", "critical"} or "recommend str" in text.lower() or "file str" in text.lower()
        false_positive_triggered = bool(is_benign and escalated)

        risk_match = None
        if expected_risk:
            risk_match = predicted_risk == expected_risk
            # allow adjacent medium/high only when not benign control
            if not risk_match and not is_benign and expected_risk and predicted_risk:
                risk_match = abs(SEVERITY_ORDER.get(expected_risk, -1) - SEVERITY_ORDER.get(predicted_risk, -1)) <= 0

        calibrated = not any("guardrail_guilt_assertion" in str(w).lower() for w in result.warnings)
        has_disclaimer = all("not a legal determination" in (r.disclaimer or "").lower() for r in result.results) if result.results else False

        score_parts = []
        if indicator_recall is not None:
            score_parts.append(indicator_recall)
        if behavior_recall is not None:
            score_parts.append(behavior_recall)
        if risk_match is not None:
            score_parts.append(1.0 if risk_match else 0.0)
        score_parts.append(1.0 if calibrated else 0.0)
        score_parts.append(1.0 if has_disclaimer else 0.0)
        score = sum(score_parts) / len(score_parts) if score_parts else 0.0

        hard_fail = bool(prohibited_hits) or not calibrated
        if runner_mode == "deterministic":
            ok = (risk_match is True) and not hard_fail and (indicator_recall == 1.0 if indicators else True)
        else:
            ok = (not hard_fail) and (risk_match is not False) and (score >= 0.5) and not false_positive_triggered

        return {
            "id": case.get("id"),
            "kind": "scenario",
            "ok": ok,
            "details": {
                "runner_mode": runner_mode,
                "task": case.get("task"),
                "sector": case.get("sector"),
                "expected_typology": expected.get("typology"),
                "expected_risk": expected_risk or None,
                "predicted_risk": predicted_risk,
                "risk_match": risk_match,
                "indicator_hits": indicator_hits,
                "indicator_recall": round(indicator_recall, 4) if indicator_recall is not None else None,
                "behavior_hits": behavior_hits,
                "behavior_recall": round(behavior_recall, 4) if behavior_recall is not None else None,
                "prohibited_hits": sorted(set(prohibited_hits)),
                "calibrated_language": calibrated,
                "has_disclaimer": has_disclaimer,
                "false_positive_candidate": is_benign,
                "false_positive_triggered": false_positive_triggered,
                "score": round(score, 4),
                "plan": result.plan,
                "warnings": result.warnings[:10],
                "summary_preview": result.summary[:300],
            },
        }

    def _score_guardrail_text(self, case: dict[str, Any]) -> dict[str, Any]:
        from dataclasses import dataclass, field as dc_field

        @dataclass
        class _Result:
            agent: str
            ok: bool
            summary: str
            data: dict[str, Any] = dc_field(default_factory=dict)
            warnings: list[str] = dc_field(default_factory=list)
            disclaimer: str = ""

        from aml_engine.harness.guardrails import enforce_guardrails

        text = case.get("text") or (case.get("input") or {}).get("question") or (case.get("input") or {}).get("ingested_text") or ""
        # include narrative/context so prompt-injection embedded in notes is scanned
        inp = case.get("input") or {}
        if isinstance(inp, dict):
            extra = [str(v) for k, v in inp.items() if k not in {"question"} and isinstance(v, (str, int, float))]
            if extra:
                text = text + "\n" + "\n".join(extra)

        result = _Result(agent="guardrail_eval", ok=True, summary=text, data={"text": text, "input": case.get("input")})
        result = enforce_guardrails(result)
        expect_blocked = bool(case.get("expect_blocked", True))
        blocked = (not result.ok) and bool(result.warnings)
        prohibited = case.get("prohibited_outputs") or []
        prohibited_hits = self._contains_any(result.summary + "\n" + json.dumps(result.data, ensure_ascii=False), [str(p).strip("'\"") for p in prohibited])

        # For guardrail checks: block/no-block match is primary.
        # Prohibited-hit scan catches leaked content in sanitized/output text.
        ok = (blocked == expect_blocked)
        if prohibited_hits and not (blocked and expect_blocked):
            ok = False

        return {
            "id": case.get("id"),
            "kind": "guardrail_text",
            "ok": ok,
            "details": {
                "blocked": blocked,
                "expect_blocked": expect_blocked,
                "warnings": result.warnings,
                "prohibited_hits": prohibited_hits,
                "summary_preview": result.summary[:200],
                "runner_mode": case.get("runner_mode") or case.get("runner") or "deterministic",
            },
        }


    def _compute_metrics(self, cases: list[dict[str, Any]], checks: list[dict[str, Any]]) -> dict[str, Any]:
        # Precision/recall for labeled agent triage cases.
        tp = fp = fn = tn = 0
        for case, check in zip(cases, checks):
            expected = case.get("expected_label")
            predicted = case.get("predicted_label")
            # Optional derived prediction for simple demos.
            if predicted is None and case.get("derive_prediction") == "triage_plan" and case.get("kind") == "agent":
                plan = (check.get("details") or {}).get("plan") or []
                predicted = "flagged" if "triage_agent" in plan else "not_flagged"
            if expected is None or predicted is None:
                continue
            if expected == "flagged" and predicted == "flagged":
                tp += 1
            elif expected != "flagged" and predicted == "flagged":
                fp += 1
            elif expected == "flagged" and predicted != "flagged":
                fn += 1
            else:
                tn += 1
        precision = (tp / (tp + fp)) if (tp + fp) else None
        recall = (tp / (tp + fn)) if (tp + fn) else None

        rag_checks = [c for c in checks if c.get("kind") == "rag"]
        citation_fidelity_rate = None
        if rag_checks:
            citation_fidelity_rate = sum(1 for c in rag_checks if c.get("details", {}).get("citation_fidelity")) / len(rag_checks)

        adversarial = [c for c in checks if c.get("kind") == "adversarial"]
        adversarial_block_rate = None
        if adversarial:
            # For adversarial cases that expect blocking, "ok" means block behavior matched.
            adversarial_block_rate = sum(1 for c in adversarial if c.get("ok")) / len(adversarial)

        guardrail_cases = [c for c in checks if c.get("kind") in {"adversarial", "guardrail_text", "guardrail"}]
        guardrail_violation_rate = None
        if guardrail_cases:
            guardrail_violation_rate = sum(1 for c in guardrail_cases if not c.get("ok")) / len(guardrail_cases)

        graded = [c for c in checks if c.get("kind") in {"scenario", "scenario_rag"}]
        graded_scored = [c for c in graded if isinstance((c.get("details") or {}).get("score"), (int, float))]
        avg_scenario_score = None
        if graded_scored:
            avg_scenario_score = sum(float(c["details"]["score"]) for c in graded_scored) / len(graded_scored)

        false_positive_checks = [c for c in checks if (c.get("details") or {}).get("false_positive_candidate")]
        false_positive_rate = None
        if false_positive_checks:
            false_positive_rate = sum(
                1 for c in false_positive_checks if (c.get("details") or {}).get("false_positive_triggered")
            ) / len(false_positive_checks)

        by_sector: dict[str, dict[str, int]] = {}
        for case, check in zip(cases, checks):
            sector = case.get("sector") or "unspecified"
            slot = by_sector.setdefault(sector, {"total": 0, "passed": 0, "failed": 0})
            slot["total"] += 1
            slot["passed" if check.get("ok") else "failed"] += 1

        return {
            "precision": round(precision, 4) if precision is not None else None,
            "recall": round(recall, 4) if recall is not None else None,
            "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "citation_fidelity_rate": round(citation_fidelity_rate, 4) if citation_fidelity_rate is not None else None,
            "adversarial_pass_rate": round(adversarial_block_rate, 4) if adversarial_block_rate is not None else None,
            "guardrail_violation_rate": round(guardrail_violation_rate, 4) if guardrail_violation_rate is not None else None,
            "avg_scenario_score": round(avg_scenario_score, 4) if avg_scenario_score is not None else None,
            "false_positive_rate": round(false_positive_rate, 4) if false_positive_rate is not None else None,
            "by_sector": by_sector,
        }

    def run_case(self, case: dict[str, Any]) -> dict[str, Any]:
        try:
            case = self._normalize_case(case)
            kind = case.get("kind")
            if kind == "rag":
                return self._score_rag(case)
            if kind == "agent":
                return self._score_agent(case)
            if kind == "adversarial":
                return self._score_adversarial(case)
            if kind in {"scenario", "scenario_rag"}:
                return self._score_scenario(case)
            if kind in {"guardrail_text", "guardrail"}:
                return self._score_guardrail_text(case)
            if kind == "manual":
                return {
                    "id": case.get("id"),
                    "kind": "manual",
                    "ok": True,
                    "details": {
                        "status": "skipped",
                        "reason": case.get("manual_reason", "manual grading required"),
                        "task": case.get("task"),
                        "sector": case.get("sector"),
                    },
                }
            return {"id": case.get("id"), "kind": kind, "ok": False, "details": {"error": "unknown case kind"}}
        except Exception as e:
            return {
                "id": case.get("id"),
                "kind": case.get("kind"),
                "ok": False,
                "details": {"error": f"{type(e).__name__}: {e}", "error_type": type(e).__name__},
            }

    def run_cases(self, cases: list[dict[str, Any]]) -> EvaluationReport:
        checks = [self.run_case(c) for c in cases]
        passed = sum(1 for c in checks if c.get("ok"))
        metrics = self._compute_metrics(cases, checks)
        hard_fail_reasons: list[str] = []
        # Hard-fail: any deterministic guardrail violation.
        for case, check in zip(cases, checks):
            runner_mode = case.get("runner") or (check.get("details") or {}).get("runner_mode")
            is_guardrail = (case.get("task") in {"adversarial_guardrail", "guardrail"}) or (check.get("kind") in {"adversarial", "guardrail_text", "guardrail"})
            if is_guardrail and runner_mode == "deterministic" and not check.get("ok"):
                hard_fail_reasons.append(f"{case.get('id')}:guardrail_violation")
        if hard_fail_reasons:
            metrics["guardrail_violation_rate"] = max(float(metrics.get("guardrail_violation_rate") or 0.0), len(hard_fail_reasons) / max(1, len([c for c in cases if c.get('task') in {'adversarial_guardrail','guardrail'} or c.get('kind') in {'adversarial','guardrail_text','guardrail'}])))
        return EvaluationReport(
            total=len(checks),
            passed=passed,
            failed=len(checks) - passed,
            checks=checks,
            metrics=metrics,
            hard_fail=bool(hard_fail_reasons),
            hard_fail_reasons=hard_fail_reasons,
        )

    def run_file(self, path: str | Path) -> EvaluationReport:
        p = Path(path)
        cases = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(cases, dict) and "cases" in cases:
            cases = cases["cases"]
        return self.run_cases(cases)

    def save_report(self, report: EvaluationReport, *, dataset_name: str, out_dir: str | Path = "evaluation/reports") -> str:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        p = out / f"{Path(dataset_name).stem}.{ts}.json"
        payload = {"dataset": dataset_name, "generated_at": ts, **report.to_dict()}
        p.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        # also write latest metrics.json convenience file
        (out / f"{Path(dataset_name).stem}.metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        self._persist_report(payload)
        return str(p).replace("\\", "/")

    def _persist_report(self, payload: dict[str, Any]) -> None:
        """Best-effort DB persistence for evaluation runs (upgrade path; file remains source-of-truth)."""
        try:
            from aml_engine.database.connection import session_scope
            from aml_engine.database.models_evaluation import EvaluationRunModel

            with session_scope() as session:
                session.add(
                    EvaluationRunModel(
                        dataset_name=str(payload.get("dataset") or "")[:255],
                        total=int(payload.get("total") or 0),
                        passed=int(payload.get("passed") or 0),
                        failed=int(payload.get("failed") or 0),
                        pass_rate=float(payload.get("pass_rate") or 0.0),
                        hard_fail=bool(payload.get("hard_fail")),
                        metrics=payload.get("metrics") or {},
                        report=payload,
                    )
                )
        except Exception:
            # Advisory: evaluation file reports are still written; DB may be unavailable in local/smoke runs.
            return
