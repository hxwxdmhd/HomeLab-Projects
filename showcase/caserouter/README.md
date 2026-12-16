# CaseRouter — Business process intake

**Portfolio work sample · synthetic data · offline routing prototype**

This public slice continues the October 2026 CaseRouter concept: process handovers, employee onboarding and lead qualification. The original demonstration displayed predefined scenarios. This revision makes routing and validation executable in an importable n8n workflow. It does not expose the original application portal, personal documents or infrastructure.

## What to try
1. Open a local n8n 2.x test instance. Import [workflow.json](workflow.json).
2. Keep the workflow inactive. Select **Execute workflow**.
3. Inspect **Validate and route** and **Regression gate**. Ten fictional fixtures exercise ordinary, ambiguous, missing and rejected inputs.

The workflow generates only structured action **drafts**. Approval is a fixture field, not authenticated human approval. No CRM, HR, mail or production system is contacted. It uses deterministic rules, not an LLM.

## Current vs intended
| Capability | Status |
| --- | --- |
| Synthetic cases, validation, routing, draft gating | Implemented in this slice |
| Regression assertions | 10 cases passed in JavaScript preflight |
| Native n8n import and execution | Historical PASS for the recorded source/hash (10/10); changed routing wrapper not rerun natively. See [verification receipt](VERIFICATION.md) |
| Real model inference, authenticated human approval, CRM integration | Not implemented |
| Measured business savings | Not measured |

## Design
Manual trigger → synthetic input → validation & classification → approval-state gate → result and regression report.

Ambiguous or unmatched inputs remain manual-review cases. Invalid or rejected inputs create no action. The prototype deliberately has no external credentials, endpoints, production data or writes.

## Next acceptance steps
- Reproduce the successful native run independently; see [verification receipt](VERIFICATION.md).
- Add an independently reviewed classification dataset, then compare deterministic rules with a structured LLM output.
- Replace fixture approval with authenticated human review and a durable audit record.
- Demonstrate a sandbox CRM write with deduplication and rollback; measure manual vs assisted handling time.

## Attribution
Hewaad Kevin Mohammad is the sole maintainer of this work sample. The requirements and project direction are his; this public revision was generated with AI assistance on 2026-12-16. Independent human reproduction and acceptance remain pending. No claim of production deployment or solely hand-written code. See the parent repository license.
