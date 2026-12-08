# Verification record

## Repository audit — 2026-12-08

**Scope:** GitHub metadata and source inspection of the public `main` branch. This audit did not execute code on a workstation or production host.

- Inspected main commit: `a878ce7b3e3204e13a3e122d039e2d0c7a3f89eb`.
- Complete repository tree was retrieved without truncation.
- Catalog: 146 entries across five products; 144 are `catalog_only`, two are `source_imported`.
- Backlog: 146 task records; 144 require source review and two are ready.
- Runtime evidence: zero catalog records currently have `runtime_verified: true`.
- Publication review must include catalog names, scopes and backlog titles, not only source files.
- Current source imports: Compose Guardian and Restore Proof.
- NoxCore is a read-only local API. It has no authentication and binds to loopback by default.
- Unified frontend, persistent task storage and live account/provider integrations are not implemented.
- The latest two observed `main` workflow runs ended with `startup_failure` before any jobs were created. This is not a test failure: no workflow job executed, so no fresh hosted CI result is available.
- No new local tests or target-device checks were run as part of this metadata-only audit.

The historical local verification below remains useful evidence for the commit and environment recorded there, but it is not a December hosted CI pass or current target-runtime qualification.

## Local verification — 2026-10-16

Environment: Linux authoring workspace, Node.js 24.19.0, npm 11.9.0, Python 3.12.14. Base repository commit: `e8720fd47c12563f533c453c7666177d93496472`.

| Command / check | Result | Scope |
|---|---|---|
| npm ci --ignore-scripts --no-audit --no-fund | PASS | Locked dependency installation; initial offline attempt lacked cached packages |
| node scripts/check-catalog.cjs | PASS | 146 unique project entries, 146 covering tasks, five products and two existing source paths |
| npm test | PASS | 13 Express API tests and six dependency-free registry/lifecycle tests |
| npm run build | PASS | NoxCore TypeScript compilation |
| python -m unittest discover -s tests -v | PASS, seven tests | Retained source assertions for Compose Guardian and Restore Proof on temporary fixtures |
| Built dist/index.js launch and real HTTP requests | PASS | Loopback health and full 146-entry catalog response; process stopped afterward |
| Tracked example settings review | PASS for this scope | Loopback, local relative paths, empty providers and disabled integration settings; no real account/device values |
| Windows / Android / workstation runtime | NOT RUN | No target-device verification in this task |
| Unified frontend and browser QA | NOT RUN | Visual selection pending |
| Hosted CI result | STARTUP_FAILURE | Run 38875825353 for commit 555916b89f0970786402494511bcdff6be9938b1 completed before any jobs or check runs were created. Detailed cause was not available through the connected read endpoints. Local tests are not a hosted CI pass. |

The registry and API are local-development components without authentication. They execute no workflow or provider calls. Configuration keys describing future adapters are declarative unless explicitly documented as consumed. Source import and passed local tests do not establish production or target-device readiness.

The three generated design concepts are visual demo alternatives. Their displayed dates, counts and evidence are illustrative; this table records the actual verification.
