# PR #33 review — 2026-12-18

Reviewed source: `fc231cb6ca2db6ce590cd6d80b81b9e9b506730e`.
Scope: trigger manifest, validator, CI wiring, Git memory, retry behavior and automatic role/skill selection.
AI-assisted review and repair; human Operator authorized this work in the conversation.

## Findings and disposition

| Severity | Finding | Evidence / resolution |
| --- | --- | --- |
| High | Validator accepted invalid retry limits and disabled revocation | Original CLI returned exit 0 for `max_run_attempts: -1` and `emergency_stop: ignore`; fixed with strict bounded/type/value checks |
| High | Missing causal event field and object-valued action accepted | Original CLI returned exit 0 after removal of `causation_id` and replacement of action with `{}`; fixed with field completeness/type checks |
| High | Critical trigger approval/action could be weakened while keeping its ID | Follow-up review added exact critical event/source/action/approval bindings and two negative tests |
| Medium | Trigger validator absent from CI | Existing Node workflow now runs validator and policy suite before npm installation |
| Medium | Retry and skill/role application were prose only | Pure retry/profile decision functions implemented and tested; actual skill loading, dispatch and persistence remain adapter work |
| Medium | Memory status could be mistaken for fresh host evidence | Append-only correction records earlier connectivity snapshot as historical; no new host check claimed |

## Verification

- Original negative probes: four invalid manifests erroneously accepted (exit 0).
- First repair cycle: 45/45 targeted tests passed.
- Second review found critical binding gap; repaired and retested: 47/47 passed (exit 0).
- `node scripts/check-trigger-registry.cjs`: PASS, 20 triggers, runtime disabled (exit 0).
- Execution environment: temporary Linux review workspace, Node v24.24.0, synthetic policy inputs.
- The bundled code-quality analyzer returned `No supported files found` for `.cjs`; its exit 0 is not
  evidence of code coverage. Manual source review and executable Node tests provide the recorded evidence.
- Hosted CI is not claimed successful by this report. CI targets Node 22; actual hosted results must be
  checked on the pushed SHA. No complete repository build or live HO-Workstation test was run here.

## PR #20 compatibility

Inspected orchestration document and job/agent schema diff at `73532fd2bd31cd1d048f14b7fedc2db0aa2fad6c`.
Reviewer/implementer/verifier/observer roles and read-only/write modes align. PR #20's broader contracts,
state store, leases and worker identity mapping remain separate. This patch creates no duplicate Task Hub,
worker registry, provider routing service or job schema. Full merge/integration compatibility is still pending.

## Remaining acceptance gaps

Production activation remains blocked on authenticated host adapters, durable attempt/lease state,
concurrent/replayed event handling, real skill loading receipts, independent verification and rollback evidence.
A pure function accepting trusted boolean inputs cannot enforce server-side authorization by itself.
This review adds no daemon, scheduler, agent spawn, training run or production deployment.

## Git receipt and hosted CI

- Code commit: `024c55b6d345d5368adddc6364de4cf28f7ed483`; all nine changed files were read back
  through GitHub and matched the locally checked contents exactly.
- Hosted [PR run 50237834205](https://github.com/hxwxdmhd/HomeLab-Projects/actions/runs/50237834205)
  and push run `50237827413` concluded failure. The PR jobs had no executed steps and no assigned runner.
- The GitHub run annotation confirmed an account-level job-start restriction. This is a hosted execution
  blocker, not evidence that the policy tests passed or failed on Node 22. Account details are omitted.
- No blind rerun was requested: the external blocker must change before a rerun provides useful evidence.
  Local 47/47 results remain valid only for the recorded Node 24 environment. Full repository CI is pending.
