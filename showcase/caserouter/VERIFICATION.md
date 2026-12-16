# Native execution receipt — 2026-12-16

- Workflow source commit: `2d0c1499b13447451473e992f0197e0fdf2f6cdd`
- SHA-256: `98697f9fdbde7a2c2e9ac9f107b623c1021336f234873ffc0715326e10790e43`
- Runtime: existing local n8n base image tagged 2.13.4-20261113; disposable container, network disabled, read-only workflow mount, 1 CPU / 768 MiB limit.
- Native CLI import: successfully imported 1 workflow.
- Native CLI execution: status success, finished true, exit 0; last node Regression gate.
- Execution: 09:58:08.283Z–09:58:10.131Z; 10/10 fixture assertions passed; externalWrites: 0 (reported by the fixture gate; workflow has no outbound nodes and container network disabled).
- JS task runner registered; Python task runner reported unavailable. This workflow uses JavaScript only.
- No production n8n database, credentials, or service configuration was used or changed.

## Reproduction

Import workflow.json into a disposable local n8n 2.x test instance, leave inactive, and execute manually. The regression gate returns passed/total and individual cases. Equivalent CLI in the same disposable instance:

```sh
n8n import:workflow --input=/demo/workflow.json
n8n execute --id=CaseRouterDemoV1 --rawOutput
```

This is a summarized receipt from an AI-assisted execution, not a signed log or independent evaluation. The tests cover the ten fixed synthetic fixtures, not real-world classification accuracy, live human approvals or external integration. Human reproduction remains pending.

## Follow-up review

The receipt above applies to its recorded source commit and hash, not the changed workflow at this head. Missing/null fixture input now returns an invalid result instead of crashing the routing wrapper. `node --test showcase/caserouter/workflow.test.cjs` runs the original ten fixtures plus two malformed-input regressions (3 tests passed). This executes the exact Code-node JavaScript outside n8n. Native import/execution of this changed revision and independent human acceptance remain unverified.
