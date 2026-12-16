# Verification record

## Repository and architecture audit — 2026-12-08

**Scope:** GitHub metadata and source inspection of public main, plus design/contract additions on the PR branch. No workstation or production host was executed.

- Public main inspected: a878ce7b3e3204e13a3e122d039e2d0c7a3f89eb.
- Catalog updated on the PR branch to 147 records across five products; two remain source-imported and 145 catalog-only.
- No catalog entry is marked runtime-verified.
- Added local-first control-plane, agent orchestration, resource optimization, evidence and project integration documents.
- Added five versioned JSON Schemas and five synthetic examples for job, agent, device, evidence and provider capabilities.
- Added a dependency-free Python test for the schema examples and public-field boundary. It has not yet been executed in this update.
- Added a catalog-only resource/process supervisor entry. No process manager or control-plane runtime was imported.
- No private host inventory, provider credentials, account/session bridge, private dataset, benchmark values or deployment manifest was added.
- The public NoxCore API remains read-only, unauthenticated and loopback-bound.
- Latest PR workflow run 48077538784 (attempt 2) created Node and Operations jobs, but both failed with zero steps. No runner/step logs or test results were available; hosted CI remains unverified. GitHub's documented workflow-log process expects setup/completion and step details for diagnosis; with no steps/logs exposed, the repository cannot establish whether the cause is runner provisioning, repository/account policy, billing or a transient GitHub-side issue.
- No local npm, Python, Windows, GPU, Docker, WSL2 or target-device checks were run for this planning update.

The previous local verification below remains historical evidence for the commit/environment recorded there. It is not a current CI pass or target-runtime qualification.

## Local verification — 2026-10-16

Environment: Linux authoring workspace, Node.js 24.19.0, npm 11.9.0, Python 3.12.14. Base repository commit: e8720fd47c12563f533c453c7666177d93496472.

| Command / check | Result | Scope |
|---|---|---|
| npm ci --ignore-scripts --no-audit --no-fund | PASS | Locked dependency installation; initial offline attempt lacked cached packages |
| node scripts/check-catalog.cjs | PASS | 146 unique project entries, 146 covering tasks, five products and two existing source paths |
| npm test | PASS | 13 Express API tests and six dependency-free registry/lifecycle tests |
| npm run build | PASS | NoxCore TypeScript compilation |
| python -m unittest discover -s tests -v | PASS, seven tests | Retained source assertions for Compose Guardian and Restore Proof on temporary fixtures |
| Built dist/index.js launch and real HTTP requests | PASS | Loopback health and full catalog response; process stopped afterward |
| Tracked example settings review | PASS for this scope | Loopback, local relative paths, empty providers and disabled integration settings |
| Windows / Android / workstation runtime | NOT RUN | No target-device verification in that task |
| Unified frontend and browser QA | NOT RUN | Visual selection pending |
| Hosted CI result | STARTUP_FAILURE | Historical run completed before jobs/check runs were created; local tests are not a hosted CI pass |

The registry and API are local-development components without authentication. They execute no workflow or provider calls. Configuration keys describing future adapters are declarative unless explicitly documented as consumed. Source import and passed local tests do not establish production or target-device readiness.

The three generated design concepts are visual demo alternatives. Their displayed dates, counts and evidence are illustrative; this table records the actual verification.
## Follow-up audit — 2026-12-08

Windows test checkout at commit 90fc82b7a2d9a49edfdd66c5a8bbe5072abc7c1c: catalog check passed (147 records/tasks); Python unittest suite passed 13 tests; npm test failed one of 19 tests because the API test hard-coded 146 records. Follow-up commit e116ea3e0497a6109a48899066c10e655c8acff9 corrects the stale assertion, tightens lifecycle evidence validation and removes a Python 3.14 deprecation warning. The new commit requires its own test run. No production service was changed.
