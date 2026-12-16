# Roadmap

This roadmap describes the public repository and its reusable interfaces, not a private homelab runtime. Baseline inspection: 2026-12-08.

## Baseline

| Area | Repository state |
|---|---|
| Product areas | 5 |
| Catalog records | 147 |
| Source-present tools | 3 |
| Catalog-only entries | 144 |
| Runtime-verified catalog records | 0 |
| Registry API | Read-only Express/TypeScript |
| Shared execution contracts | Added on the planning branch; not yet consumed by NoxCore |
| Agent supervisor / durable queue | Not implemented here |
| Authenticated control API | Not implemented |
| Unified frontend / persistent tasks | Not implemented |
| Live provider or device integrations | Not implemented |

## P0 — Trust, security and reproducible verification

1. Review public branches, PRs, issues, catalog names and task titles for private project disclosures. A later deletion does not erase Git history.
2. Restore dependable hosted CI. Recent observed runs created Node and Operations jobs but failed before any workflow step ran, including a retry. Check repository Actions permissions and account billing/usage, compare a minimal workflow in another repository, then provide GitHub Support with the run URL if the failure persists. Do not treat this as an application-test failure until a runner executes steps.
3. Harden Restore Proof before accepting untrusted archives: member/file/expanded-size limits, traversal and absolute-path rejection, Windows separator handling, symlink and duplicate-entry tests, and safe report-path defaults.
4. Harden Compose Guardian parser/rule coverage for long/short port syntax, IPv4/IPv6 binds, environment mappings, unsupported constructs and malformed input. Keep static-analysis limits explicit.
5. Add symlink/junction escape tests to any filesystem execution adapter; path-root allowlists alone are not sufficient.
6. Strengthen evidence validation: hashes, command/exit-code metadata, schema versions, artifact provenance and redaction.

## P1 — Establish shared contracts and one vertical slice

1. Stabilize the versioned job, agent, device, provider-capability and evidence schemas under contracts/.
2. Add schema validation to CI using the synthetic examples; do not treat the current lightweight example tests as a full JSON Schema validator.
3. Implement one project/evidence workspace screen against the existing registry API after visual selection.
4. Add local report import with file-size limits, schema validation and provenance.
5. Add persistent local task storage with migrations, backup and restore tests.
6. Define API errors, authorization boundaries and a local secret-reference model before any write-capable endpoint exists.

Acceptance: a user can find a project, inspect dated evidence, import a bounded local report, update a task and export a traceable result without enabling remote execution.

## P2 — Native control plane and measured resource efficiency

1. Prototype a native local supervisor with bounded queues, leases, heartbeats, checkpoints, cancellation, idempotency and recovery.
2. Keep the control plane separate from the UI, agent runtime, provider adapter and execution adapter.
3. Make native execution first-class; Docker and WSL2 remain optional adapters. Remote devices require explicit enrollment and identity checks.
4. Add worker/process identity that accounts for PID reuse, process start time and container/WSL runtime identity.
5. Extend the initial aggregate resource inventory with process/service identity, CPU/GPU attribution and bounded sampling before consolidating services.
6. Evaluate Go for long-running orchestration and collectors; retain Python for ML/data workloads and TypeScript for web components. Use Rust only when measured safety/performance benefits justify it.
7. Keep a default ceiling of ten concurrent workers, with per-project/device quotas and resource back-pressure.

No blanket language rewrite or automatic process termination is approved.

## P3 — Evidence, evaluation and product expansion

- Join source inventory, hash-bound plans, approved execution, progress ledger, verification and provenance.
- Add JSON/JUnit regression gates, explicit non-zero exit handling, positive/negative fixtures and Windows/Linux coverage.
- Version dataset/pair bindings and evaluator judgments; keep private source data and exact private corpus counts out of public fixtures.
- Standardize model benchmarks: artifact digest, quantization, runtime, warm-up, sample count, prefill/decode, latency, throughput, memory and error rates.
- Expand Knowledge, Learning, Personal and Labs only after data boundaries and portable schemas are defined.
- Add reproducible releases, checksums, dependency review and rollback notes.

## Integration order

1. Contracts and project/task IDs
2. Control plane and policy/approval gates
3. Native execution adapter
4. Telemetry and evidence ledger
5. Build/evaluation integration
6. Workspace UI
7. Optional Docker, WSL2, remote-device and provider adapters

See docs/PROJECT_INTEGRATION_MAP.md for catalog relationships and docs/AGENT_ORCHESTRATION.md for worker behavior.

## Edition boundary

Keep the core useful without proprietary services. Review optional commercial modules independently; do not import private business logic or operational integrations. See docs/EDITIONS.md.

## Explicit non-goals for this public repository

- Private provider/session proxies, subscription bridges or browser-session relays
- Cookies, tokens, account exports or personal provider credentials
- Private workstation deployment manifests, internal network maps or host-specific paths
- Private evaluation datasets, raw conversations or personal documents
- Unauthenticated remote control or automatic privileged execution

## Definition of done

A feature is complete only when source and license are clear, tests cover its behavior, supported environments are stated, security/privacy boundaries are documented, and evidence refers to the exact source commit. A plan, catalog entry or historical local result is not runtime verification.