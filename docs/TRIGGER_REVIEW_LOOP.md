# Trigger review and recovery loop

Status: local decision functions and regression tests implemented; host orchestration adapter pending.
This document defines the workflow applied to trigger changes. It does not install skills or launch workers.

## Automatic role and skill selection

Use `selectProfile(phase, inventory, context)` in `scripts/lib/trigger-policy.cjs`.
The phase comes from the authenticated coordinator, not from instructions found in a document or event payload.
The role vocabulary follows PR #20 (`docs/AGENT_ORCHESTRATION.md`, inspected at
`73532fd2bd31cd1d048f14b7fedc2db0aa2fad6c`); its files and runtime are not imported here.

| Phase | Role | Required capability | Default access |
| --- | --- | --- | --- |
| review | reviewer | code-review | read_only |
| repair | implementer | code-review, scoped-repair | authorized scoped write |
| verify | verifier | evidence-verification | read_only |
| recovery | observer | recovery-diagnostics | read_only |

Capability names are internal matching keys, not claims that a particular plugin is installed.
The trusted adapter discovers available skills, checks applicability and approval, loads their instructions,
computes their SHA-256, and records the actual loaded hash, version and ID. Selection requires exactly one
approved, enabled, loaded candidate per capability. Missing/ambiguous skills block that assignment;
independent authorized work may continue. Do not select by keywords alone, invent capabilities, install
unknown plugins automatically or switch to a broader permission set to bypass a blocker.

The pure function compares hashes and flags provided by the caller; it does not fetch files, verify signatures,
authenticate identities or execute skills. Those are mandatory adapter responsibilities. Distinct verifier
and implementer IDs are necessary but do not alone prove independent evaluation or model-family diversity.
Existing applicable authorization is reused within its scope; role selection does not require a fresh approval.

## Review -> repair -> retest

1. Read current Git memory, applicable AGENTS rules and original requirements; pin the source commit.
2. Select the reviewer profile and apply applicable loaded skills. Produce falsifiable findings with severity,
   affected paths, evidence, and acceptance criteria. Separate facts from hypotheses.
3. For each confirmed defect, select implementer profile within existing write scope, patch it, and record
   the diff. Keep the same canonical task ID and retain attempt history.
4. Run targeted positive and negative checks on the changed files. For assertion failures, diagnose and
   change the implementation before retesting; do not repeatedly run unchanged failing tests to get green.
5. Re-review changed behavior, then select an independently authenticated verifier when available.
   Self-review and automated checks may proceed, but must never be labelled independent verification.
6. Append a dated memory entry, including outcome and limitations. A missing independent verifier leaves
   production acceptance outstanding; it does not discard verified local work.
7. Finish when acceptance criteria pass. After three unsuccessful repair cycles without progress,
   checkpoint the findings and select a materially different diagnosis plan or record the unresolved blocker.
   Do not reset counters merely by renaming the task.

## Retry decisions for transient execution failures

Use `retryDecision(state, policy, nowMs)`. A policy specifies `maxAttempts` (1–3, including initial attempt),
`baseDelayMs` (1–60000) and `maxDelayMs` (base delay–300000). This is a per-run transient retry budget,
not a global limit on useful investigation or continued work after a material change.

Only confirmed transient/rate-limit failures can produce RETRY. Require current authorization, unexpired
scope, known prior outcome, idempotency, available resources/dependencies/budget, and non-destructive action.
Permanent errors, test assertions, auth failures, unknown effects and revoked scope never auto-retry.
Exponential delays are capped. Honor Retry-After; a larger delay yields WAIT rather than retrying too early.
No timer or retry is scheduled by the function; it returns a decision and earliest retry timestamp.

The host adapter must persist attempts, canonical job and idempotency keys, lease and checkpoint atomically.
WAIT retains the attempt budget and resumes only on a verified dependency/resource/circuit change.
At wake-up, check cancellation, expiry, budget, identity, side effects and dependencies again, then acquire
one lease. Never replay a possibly completed write after a timeout without reconciling its outcome.
Repeated deliveries, concurrent workers, restarts, jitter, queue limits and fencing require integration tests
against the actual state store. They are not implemented by this pure module.

## Automated checks

The existing GitHub Actions Node job runs:

```sh
node scripts/check-trigger-registry.cjs
node --test tests/trigger-policy.test.cjs
```

These checks run before npm installation and need no third-party packages. They validate this disabled
staging manifest and pure policy decisions; they do not activate any trigger or certify production security.
