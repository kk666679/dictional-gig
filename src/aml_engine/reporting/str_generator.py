from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aml_engine.core.config import resolve_project_path

DISCLAIMER = "This draft is for compliance review only. It is not a legal determination of guilt or wrongdoing."


@dataclass
class STRDraft:
    case_id: str
    entity_id: str
    payload: dict[str, Any]
    path: Path | None = None

    def to_json(self) -> str:
        return json.dumps(self.payload, indent=2, default=str)

    def to_text(self) -> str:
        p = self.payload
        lines = [
            f"STR DRAFT - {p.get('case_id')}",
            f"Entity: {p.get('entity_id')}",
            f"Classification: {p.get('classification')} (score {p.get('score')})",
            f"Generated: {p.get('generated_at')}",
            "",
            "Why flagged:",
        ]
        for hit in p.get("explanation", {}).get("rule_hits", []):
            lines.append(f"- {hit.get('rule_id')} weight={hit.get('weight')}: {hit.get('evidence')}")
        lines += ["", f"Disclaimer: {p.get('disclaimer', DISCLAIMER)}"]
        return "\n".join(lines)


class STRGenerator:
    def __init__(self, output_dir: str | Path = "data/reports"):
        self.output_dir = resolve_project_path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate(self, *, case_id: str, entity_id: str, score: float, classification: str,
                 explanation: dict[str, Any], transactions: list[dict[str, Any]] | None = None,
                 findings: list[dict[str, Any]] | None = None, extra: dict[str, Any] | None = None) -> STRDraft:
        payload = {
            "case_id": case_id,
            "entity_id": entity_id,
            "classification": classification,
            "score": score,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "explanation": explanation,
            "transaction_summary": {
                "count": len(transactions or []),
                "total_amount": sum(float(t.get("amount", 0)) for t in (transactions or [])),
            },
            "findings": findings or [],
            "disclaimer": DISCLAIMER,
        }
        if extra:
            payload.update(extra)
        path = self.output_dir / f"{case_id}.json"
        path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        # also text
        draft = STRDraft(case_id=case_id, entity_id=entity_id, payload=payload, path=path)
        (self.output_dir / f"{case_id}.txt").write_text(draft.to_text(), encoding="utf-8")
        # optional PDF
        self._render_pdf(payload, self.output_dir / f"{case_id}.pdf")
        return draft

    def _render_pdf(self, payload: dict[str, Any], path: Path) -> None:
        # Prefer reportlab, fall back to a minimal single-page PDF.
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas  # type: ignore

            c = canvas.Canvas(str(path), pagesize=A4)
            y = 800
            c.setFont("Helvetica-Bold", 12)
            c.drawString(40, y, f"STR Draft - {payload.get('case_id')}")
            c.setFont("Helvetica", 9)
            y -= 20
            for line in json.dumps(payload, indent=2, default=str).splitlines()[:80]:
                c.drawString(40, y, line[:110])
                y -= 12
                if y < 40:
                    c.showPage(); y = 800; c.setFont("Helvetica", 9)
            c.save()
            return
        except Exception:
            pass
        # minimal fallback PDF (valid enough for download)
        text = f"STR Draft {payload.get('case_id')} entity={payload.get('entity_id')} score={payload.get('score')}"
        content = f"BT /F1 12 Tf 40 800 Td ({text.replace('(','[').replace(')',']')}) Tj ET"
        objects = []
        objects.append("1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj")
        objects.append("2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj")
        objects.append("3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj")
        objects.append(f"4 0 obj << /Length {len(content)} >> stream\n{content}\nendstream endobj")
        objects.append("5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj")
        body = "%PDF-1.4\n" + "\n".join(objects) + "\n%%EOF\n"
        path.write_bytes(body.encode("latin-1", errors="ignore"))
