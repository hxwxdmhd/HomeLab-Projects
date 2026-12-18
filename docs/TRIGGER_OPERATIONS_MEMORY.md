# HLS Trigger Operations Memory — Decision & Execution Journal

> Canonical, Git-versioned **project memory** for the scoped HKM/HLS/NEXUS/Unsloth trigger-architecture rollout.
> Maintainer: sole human Operator. AI-generated entries are drafts/evidence reports, never independent authorization.
> Public repository: **never record secrets, tokens, private personal data, unredacted logs, internal host identifiers or sensitive configuration.**

## Purpose and authority

- This document records operator decisions, trigger-design changes, implementation checkpoints, actual execution receipts, outstanding blockers, reversals, and verified outcomes.
- Read this file together with [TRIGGER_REGISTRY.md](./TRIGGER_REGISTRY.md), the current [trigger manifest](../workflows/trigger-registry.v1.json), applicable repository rules and any newer Operator instruction **before** planning or executing trigger-related work.
- Git history provides change provenance and durable retrieval **once this branch is merged or deliberately retained**. This document does not automatically enter ChatGPT memory or cause agents to read it unless their workflow retrieves it.
- **Approval is not deployment.** A design approval cannot be extrapolated to unrestricted host writes, service restarts, secrets access, privilege escalation, workflow activation, training, scheduling, or production promotion.
- Record evidence separately from claims. Unverified agent statements must never become verified runtime state solely because they appear here.
- If this log conflicts with a newer explicit Operator instruction, preserve the old entry and append a superseding entry with the new source and exact scope. Runtime permission still requires an appropriate authorization check.

## Current snapshot (as of 2026-12-18)

| Field | Verified or declared state | Basis |
| --- | --- | --- |
| Architecture decision | **OPERATOR-APPROVED (scoped design/rollout direction)** | Explicit Operator approval in the 2026-12-18 conversation |
| Git implementation | **DRAFT PR #33** in `hxwxdmhd/HomeLab-Projects`; declarative manifest and static validator committed | [PR #33](https://github.com/hxwxdmhd/HomeLab-Projects/pull/33) |
| Live HO-Workstation | **UNAVAILABLE FOR INSPECTION** via all 5 Remote Desktop Commander links checked in this session | Live tool response on 2026-12-18; connectivity may change |
| Production status | **NOT ACTIVATED / NOT VERIFIED** | Manifest declares `active: false`; no live activation receipt |
| Tests | **NOT ESTABLISHED** for CI, host integration and production | No test output or deployment evidence obtained |
| Related work | Draft orchestration PR #20 requires compatibility review | [PR #20](https://github.com/hxwxdmhd/HomeLab-Projects/pull/20) |
| This memory policy | **OPERATOR-REQUESTED** to use an extra Git documentation file for durable logging/memory | Explicit Operator message on 2026-12-18 |

## Durable journal rules

1. **On run start:** fetch the current Git branch/ref and commit SHA; read this file, `TRIGGER_REGISTRY.md` and the manifest; inspect newer user/operator messages and applicable policies. Never trust stale copies without a freshness check.
2. **Before a write or execution:** look up the canonical task and recent entries; verify scope, expiry, revocation, available capabilities, idempotency, security rules and resource budgets.
3. **When a decision or transition occurs:** append a new dated entry to the journal. Record event ID, source, actor (human/assistant/tool), affected task/trigger, approval scope, state before/after, available evidence and next step.
4. **For external actions:** include verifiable receipt URLs, commit SHAs, run IDs and test outputs when available. Redact secrets and sensitive endpoints. If the receipt is not available, mark `UNVERIFIED`.
5. **Never rewrite prior decisions silently:** correct or overturn an earlier entry by appending `supersedes: <entry-id>` and the reason. Preserve raw provenance through Git history.
6. **After failed work:** record root cause as hypothesis until tested; record retry count, next allowed wake-up condition, and actual blocking dependency. Do not duplicate canonical tasks.
7. **At completion:** require independent verification and link BuildProof/EvalGate evidence; otherwise status stays `AWAITING_EVIDENCE`.
8. **Concurrent writers:** fetch the latest blob SHA, reconcile diffs, then write once with an optimistic-concurrency check. On SHA conflict, re-read and retry without discarding other entries.
9. **Git scope:** stage change on the existing PR branch. Merge only through reviewed repository process. Until merge, this document is versioned in the PR branch, not in `main`.
10. **Privacy and retention:** this public Git file stores minimum necessary operational metadata. Secret/sensitive evidence stays outside Git in authorized storage; reference only sanitized evidence IDs.

## Journal entry schema

Use this template for all new records (state changes have an explicit before/after, even if `unknown`):

~~~yaml
id: TRG-YYYYMMDD-NNN
recorded_at: YYYY-MM-DDTHH:MM:SS+01:00  # actual timestamp; omit time rather than invent one
actor: operator | assistant | github | host | ci | evalgate
source: conversation | commit_url | pr_url | tool_receipt | host_log
scope: task_id / trigger_id / PR / repository
event: approved | proposed | changed | blocked | executed | tested | verified | revoked
previous_state: unknown
new_state: unknown
authorization: none | scoped-approval:<evidence-reference>
evidence: []
confidence: observed | operator-declared | inferred | unverified
supersedes: null
next_action: ...
~~~

## Append-only decision and execution log

### TRG-20261218-001 — Scoped trigger architecture accepted

- **Date:** 2026-12-18 (time not captured).
- **Actor/source:** Human Operator, explicit approval in conversation.
- **Scope:** Trigger Registry, state and dependency/recovery management, approval gates, framework adapters, evidence/evaluation contract.
- **Before → after:** `PROPOSED` → `APPROVED_FOR_STAGED_IMPLEMENTATION`.
- **Provenance:** Operator-declared. Approval is limited to this rollout; no unconditional production bypass.
- **Next:** use approved architecture, verify actual host state and stage with independent safety checks.

### TRG-20261218-002 — Draft repository implementation observed

- **Date:** 2026-12-18 (inspection; exact time not recorded).
- **Actor/source:** GitHub repository inspection.
- **Scope:** [HomeLab-Projects PR #33](https://github.com/hxwxdmhd/HomeLab-Projects/pull/33).
- **Before → after:** `DESIGN_ONLY` → `DECLARATIVE_DRAFT_PRESENT`; not executable runtime promotion.
- **Evidence:** PR #33 is open and draft on branch `feature/trigger-registry-approval-20261218`; includes `docs/TRIGGER_REGISTRY.md`, `scripts/check-trigger-registry.cjs` and `workflows/trigger-registry.v1.json`. Manifest `active: false`.
- **Next:** reconcile against existing PR #20 and run tests before considering activation.

### TRG-20261218-003 — Host-access blocker observed

- **Date:** 2026-12-18 (inspection; exact time not recorded).
- **Actor/source:** Remote Desktop Commander connectivity inspection (5 connected accounts).
- **Scope:** HO-Workstation live integration checks.
- **Before → after:** `HOST_ACCESS_UNKNOWN` → `BLOCKED_HOST_OFFLINE`.
- **Evidence:** All currently registered HO-Workstation devices appeared offline. No local read/write/execute happened through this connector.
- **Next:** retry *read-only* host inventory when the operator restores a connection; do not infer that the host itself is powered down.

### TRG-20261218-004 — Git-backed operations memory approved

- **Date:** 2026-12-18 (time not captured).
- **Actor/source:** Human Operator, explicit request to use a separate Git documentation file.
- **Scope:** Trigger-architecture approvals, operational decisions, execution receipts, and durable project context.
- **Before → after:** `MEMORY_FILE_REQUESTED` → `AUTHORIZED_FOR_PR_BRANCH_DOCUMENTATION`.
- **Evidence:** Operator message in this conversation. File creation/commit must be checked through GitHub separately.
- **Next:** keep future entries append-only, reference this file from agent/repository guidance, verify the committed result.

## Review and next gates

- [ ] Reconcile overlapping contracts with PR #20 and the canonical Task Hub (no duplicate tasks).
- [ ] Host version inventory / n8n–LangGraph–Unsloth compatibility evidence.
- [ ] Authentication, lease, deduplication, replay, revocation and path security tests.
- [ ] Staging and shadow-run evidence, independently evaluated.
- [ ] Controlled production activation with exact approved scope and rollback proof.

**Operator policy:** Continue recording facts and blocked steps; never promote a status from `planned` to `executed` or `verified` without the corresponding tool/evidence record.

### TRG-20261218-005 — Git-backed memory implemented on draft branch

- **Date:** 2026-12-18 (actual time not captured).
- **Actor/source:** GitHub connected tool write receipts and read-back verification.
- **Scope:** `hxwxdmhd/HomeLab-Projects`, draft PR #33, branch `feature/trigger-registry-approval-20261218`.
- **Before → after:** `AUTHORIZED_FOR_PR_BRANCH_DOCUMENTATION` → `COMMITTED_AND_READ_BACK_ON_DRAFT_BRANCH`.
- **Evidence:** Created this file at commit `546440339832cee9f6e22f80896fa1f3c85216eb`; linked from `docs/TRIGGER_REGISTRY.md` at `89845ed97b639f13e38ba4a122844e8c798a003d`; added trigger-related agent read/write rule to `AGENTS.md` at `2eebb3181a4e6418a155c39c81aedec0f17c3599`. GitHub read-back confirmed the file and five changed files in PR #33.
- **Limits:** PR #33 remains draft and open. No merge, host deployment, automatic background logging, or live enforcement was performed.
- **Next:** Maintain this document for trigger-related subsequent changes; link corresponding receipts and merge only after required reviews/tests.

### TRG-20261218-006 — Review, repair/retest loop and role/skill decisions

- **Date:** 2026-12-18 (time omitted; no invented execution timestamp).
- **Actor/source:** Operator requested review with looped retries and automatic skill/role application;
  assistant inspected GitHub source `fc231cb6ca2db6ce590cd6d80b81b9e9b506730e` and ran local checks.
- **Scope:** PR #33 source, staging policy helpers, targeted tests, CI wiring and agent instructions.
- **Before → after:** `STATIC_DRAFT_UNTESTED` → `LOCAL_POLICY_TESTED_HOST_INTEGRATION_PENDING`.
- **Evidence:** [Review report](./TRIGGER_REVIEW_20261218.md). Four unsafe original configurations
  reproduced as accepted. First cycle 45 tests passed; second cycle fixed critical-binding bypass;
  47 tests passed. Static validator passed with 20 disabled staging triggers. Commands and limits in report.
- **Supersedes:** Test-status row in the initial snapshot only for local targeted tests. Other historical
  entries are retained. Earlier offline-device statements describe a prior observation, not current host status.
- **Skills/roles:** Applicable code-review guidance loaded and applied; logical review/repair/test phases
  performed by the same assistant with executable checks, not independent human/model verification.
- **Limits:** Pure retry/profile decisions implemented. Trusted skill loader, persistent scheduler and live
  adapters pending. Git push receipt/hosted CI and independent production acceptance must be checked separately.
- **Next:** Validate pushed content and hosted checks; complete authenticated adapter integration and
  independent evaluation before activation. Existing scoped authorization continues; no duplicate tasks created.

### TRG-20261218-007 — Git content verified; hosted CI cannot start

- **Date:** 2026-12-18 (Europe/Berlin; exact inspection time not recorded).
- **Actor/source:** GitHub write/read-back receipts, Actions API job records and visible run annotations.
- **Scope:** PR #33, code commit `024c55b6d345d5368adddc6364de4cf28f7ed483`.
- **Before → after:** `LOCAL_POLICY_TESTED_HOST_INTEGRATION_PENDING` →
  `GIT_CONTENT_VERIFIED_HOSTED_CI_START_BLOCKED`.
- **Evidence:** All nine changed files matched local contents after read-back. PR run
  [50237834205](https://github.com/hxwxdmhd/HomeLab-Projects/actions/runs/50237834205) failed before any
  job steps, without an assigned runner. GitHub's visible annotation confirmed an account-level start
  restriction; private account details are deliberately omitted. The push run also failed.
- **Retry decision:** Wait for the external start restriction to clear; do not repeat the same unchanged
  run. The review/repair loop completed two local cycles with 47/47 tests passing on the final code.
- **Limits:** No successful hosted CI, complete repository build, independent evaluator, merge or live
  activation is claimed. This entry and the report receipt are documentation-only follow-up changes.
- **Next:** Once the start restriction clears, rerun CI on the current PR head; then complete remaining
  host adapters, durable state, integration checks and independent staging evaluation.
