# Skills

This folder contains operational skill packages used by the AML agent ecosystem.

## Available Skills

| Skill | Path | Purpose |
|---|---|---|
| `malaysian-aml-expert` | `skills/malaysian-aml-expert/SKILL.md` | Malaysian AML/CFT domain guidance (AMLA 2001, BNM, STR/CTR, CDD/EDD, PEP/BO). |
| `aml-alert-triage` | `skills/aml-alert-triage/SKILL.md` | Evidence-backed alert triage and prioritization. |
| `sar-narrative-drafting` | `skills/sar-narrative-drafting/SKILL.md` | Draft STR/SAR narratives for human review. |
| `aml-rag-investigator` | `skills/aml-rag-investigator/SKILL.md` | Retrieval-grounded case evidence Q&A. |

## Skill Contract

Each skill package includes:

- YAML metadata (id, role, tools, triggers, guardrails)
- purpose and when-to-use guidance
- input/output contract
- human-review and compliance guardrails

## Guardrails

- Skills produce review-support outputs only.
- No skill may make a legal determination of guilt.
- No skill may submit STRs or take customer-impacting actions autonomously.
- Material claims must cite platform evidence (rule/transaction/case/evidence IDs).
