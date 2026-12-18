# HLS Trigger Registry — approved architecture, staging contract

**Design decision:** Accepted by the Operator on 2026-12-18 for the scoped HKM/HLS/NEXUS/Unsloth trigger-architecture rollout. **This is not evidence of deployment, a blanket production approval, or permission to bypass pre-execution gates.**

## Scope and separation
- Central trigger catalog and normalization, deduplication, identity and correlation.
- Task Hub and PostgreSQL are intended as authoritative task/run state (not Qdrant).
- Control Plane enforces per-action authorization, revocation, resource and security policy.
- n8n handles deterministic event/schedule workflows; LangGraph agent reasoning/checkpoints; Temporal optional durable execution; LiteLLM model routing; MLflow/EvalGate evidence; Qdrant/NEXUS research retrieval.
- The current committed manifest is declarative only. No executable worker, webhook, schedule, integration, or provider call is enabled.

## Required run sequence
`event -> validate schema + provenance -> idempotency -> resolve canonical task -> authorize scope -> check dependencies/resources/security -> lease worker -> execute -> evidence + evaluation -> state transition`.

## Promotion gates
1. Inspect live installed versions and discover canonical tasks/workflows; map trigger IDs without duplicates.
2. Integrate with an authenticated, persistent state store. Implement outbox/inbox and deduplication across restarts.
3. Enforce server-side file access restrictions and narrowly scoped, expiring operator approvals. Revocation must prevent further side effects.
4. Implement circuit breaking, bounded retries, lease expiry, heartbeat recovery and checkpoint-aware resumption.
5. Demonstrate tests for duplicate/out-of-order events, replay, stale grants, authorization failures, symlink/race/path attacks, crashed workers, provider failure, exhausted budget, missing evidence and rollback.
6. Run staging with synthetic fixtures, then shadow evaluation on the actual host, then controlled canary, then scoped production activation only on passing evidence.
7. Update BuildProof, EvalGate and operator-facing audit with source hashes, tests and deployment receipts. Never mark completion based only on an agent statement.

## Verification and release state
- Static manifest defaults: `active: false`, `target_environment: staging`, `default_policy: fail_closed`.
- Check syntax/shape: `node scripts/check-trigger-registry.cjs` (static only).
- HO-Workstation Remote Desktop Commander links were offline during the 2026-12-18 inspection. **No live host validation, mutation, deployment or CI result is asserted here.**
- Existing draft PR #20 adds orchestration contracts and is related but must be reconciled before merging. Do not silently duplicate its contracts or alter its review state.
- Provenance: AI-assisted draft prepared for sole-maintainer review. Human approval covers design direction; production evidence remains outstanding.

## Durable operator and execution memory
- Canonical append-only Git journal: [TRIGGER_OPERATIONS_MEMORY.md](./TRIGGER_OPERATIONS_MEMORY.md).
- Read it at the start of trigger-related agent/workflow work; append approved decisions, status changes, verified execution receipts, blockers and superseding corrections with provenance.
- Git documentation is durable project context, **not** implicit ChatGPT memory, a live runtime truth source, or replacement for per-action authorization and Task Hub state.
- Until PR #33 merges, the journal is available on its draft branch only. Do not mark approvals as deployments.

## Tested policy helpers and review workflow

[TRIGGER_REVIEW_LOOP.md](./TRIGGER_REVIEW_LOOP.md) defines automatic phase-to-role/capability
selection and the repair/retest loop. `scripts/lib/trigger-policy.cjs` implements pure retry and
profile-selection decisions, not a production orchestrator. CI runs its targeted regression suite.
The static validator now rejects invalid budgets, missing causal fields, weakened mandatory rules,
changed critical trigger bindings and malformed trigger values. Runtime adapters remain pending.
