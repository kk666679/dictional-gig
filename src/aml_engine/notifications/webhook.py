from __future__ import annotations

import json
import os

import httpx

from aml_engine.core.logging import configure_logging


def _post_json(url: str, payload: dict) -> None:
    with httpx.Client(timeout=5.0) as c:
        for _ in range(3):
            r = c.post(url, json=payload)
            if r.status_code < 500:
                return


def notify_high(entity_id: str, score: float, rule_hits: list[str]) -> None:
    payload = {"entity_id": entity_id, "score": score, "classification": "HIGH", "rule_hits": rule_hits}
    url = os.getenv("AML_WEBHOOK_URL")
    slack = os.getenv("AML_SLACK_WEBHOOK_URL")
    teams = os.getenv("AML_TEAMS_WEBHOOK_URL")
    try:
        if url:
            _post_json(url, payload)
        if slack:
            _post_json(slack, {"text": f"[AML HIGH] entity={entity_id} score={score:.2f} rules={','.join(rule_hits)}"})
        if teams:
            _post_json(teams, {"text": f"[AML HIGH] entity={entity_id} score={score:.2f} rules={','.join(rule_hits)}"})
    except Exception:
        return
