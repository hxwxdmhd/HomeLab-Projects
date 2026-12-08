# Project integration map

This map groups existing catalog entries by shared contracts and dependency order. It does not claim that private or separately maintained implementations are present in this public repository.

## Shared platform layers

| Layer | Catalog entries | Shared responsibility |
|---|---|---|
| Project registry and workspace | AUD-01, NEW-12, NEW-27 | Stable project/task IDs, product navigation and local work queue |
| Control plane and agent runtime | AUD-01, AUD-02, AUD-03, AUD-05, NEW-24 | Scheduling, capabilities, worker leases, execution policy and continuity |
| Telemetry and resource management | AUD-07, AI-12, NEW-26, NEW-43 | Process/device health, resource budgets, incidents and worker attribution |
| Build and artifact evidence | NEW-01, NEW-13, NEW-40, ADM-13 | Source inventory, hash-bound plans, execution records, restore and release proof |
| Evaluation and quality | AI-07, NEW-07, EXT-14, AI-13 | Regression gates, dataset provenance, model comparisons and independent review |
| Provider capability contracts | NEW-02, NEW-04, NEW-17, NEW-18, NEW-19, NEW-20, NEW-22 | Capability metadata, local mocks, quotas and privacy-aware routing inputs |
| Knowledge and context | NEW-15, NEW-29, EXT-05, EXT-06, EXT-07, EXT-34 | User-controlled export/import, provenance, redaction and portable context |
| Privacy and egress | AUD-28, NEW-28 | Local redaction, data classification and explicit egress decisions |

## Dependency order

1. **Foundation:** versioned project/task/job/device/agent/evidence contracts.
2. **Control:** local supervisor, queue, leases, checkpoints, cancellation and approval gate.
3. **Execution:** native adapter first; Docker/WSL2 adapters remain optional; remote devices require enrollment.
4. **Observability:** worker identity, CPU/RAM/GPU attribution and clear simulated/real labels.
5. **Quality:** build verification, dataset provenance, JSON/JUnit regression gates and model benchmark records.
6. **Experience:** project/work queue and evidence views backed by the same APIs.
7. **Expansion:** Knowledge, Learning, Personal and Labs adapters only after their data boundaries and export formats are specified.

## Reuse and separation rules

- Share schemas and test fixtures before merging source repositories.
- Keep the scheduler separate from the execution adapter and from the UI.
- Keep model/provider routing separate from agent role and task state.
- Keep evaluation judgments separate from raw source datasets.
- Keep project/task metadata separate from runtime telemetry.
- Preserve upstream license notices, source history and rollback options.
- A catalog entry remains catalog-only until its source is reviewed and imported. A private implementation or a conversation describing work does not change that status.

## Public/private boundary

This repository may contain generic interfaces, synthetic fixtures and independently reusable tools. It must not contain private provider/session routing, subscription bridges, browser state, credentials, personal account exports, internal host/network inventories, private evaluation data or production deployment manifests.