# Roadmap

This roadmap describes the public repository, not a private homelab runtime. Status is based on inspection of the public `main` branch on 2026-12-08.

## Baseline

| Area | Verified repository state |
|---|---|
| Product areas | 5 |
| Catalog records | 146 |
| Source-imported tools | 2 |
| Catalog-only projects awaiting source review | 144 |
| Runtime-verified catalog records | 0 |
| Project/task backlog | 146 matching task records |
| Unified frontend | Not implemented; visual direction not selected |
| Persistent task storage | Not implemented |
| Live account/provider integrations | Not implemented |
| Lifecycle workflows | Declarative and inactive |

The two imported Operations tools are Compose Guardian and Restore Proof. The catalog is not a service-health dashboard, and a source import is not proof of a working deployment.

## P0 — Trust, safety and reproducible verification

1. **Keep the public boundary explicit.** Review project names, scopes, task titles, source files, public branches, pull requests and issue content before treating them as release material. Private projects should not be listed by private repository name or detailed scope in this public catalog. Personal account/session bridges, credentials, browser state, private host/network identifiers and internal operational traces do not belong here.
2. **Restore dependable hosted CI.** The latest observed runs on `main` ended in `startup_failure` before jobs were created. Diagnose runner/workflow startup and obtain a fresh hosted run before relying on CI as a release gate.
3. **Harden Restore Proof before untrusted archive use.**
   - Add configurable limits for ZIP member count, individual file size and total expanded bytes.
   - Test traversal, absolute paths, Windows path separators, symlinks, duplicate entries and malformed manifests.
   - Avoid following symlinks during manifest verification.
   - Redact absolute source paths in reports by default, with explicit opt-in for local diagnostics.
4. **Harden Compose Guardian.**
   - Expand parser and rule tests for long/short port syntax, IPv4/IPv6 binds, environment mappings, unsupported Compose constructs and malformed input.
   - Keep static-analysis limitations explicit; do not imply image or runtime scanning.
   - Ensure report paths and evidence are safe to publish.
5. **Strengthen evidence contracts.** Validate source-hash formats, command/environment metadata, result schemas and release references instead of accepting arbitrary non-empty strings.

## P1 — Complete the Operations vertical slice

1. Select one of the three concepts in `design/SELECTION.md`; no visual direction is selected yet.
2. Implement one accessible, responsive workspace screen backed by the existing registry API.
3. Show catalog status, historical evidence, current verification and blockers as separate concepts.
4. Add explicit local report import with file-size limits, schema validation and provenance.
5. Add persistent local task storage with versioned migrations and tested backup/restore.
6. Publish an API contract and consistent error/validation behavior.

Acceptance: a user can find a project, inspect evidence, import a bounded local report, record a task update and export a traceable result without enabling remote execution.

## P2 — Expand product areas selectively

- **Knowledge:** define an export/import schema, provenance model and synthetic fixtures before implementing parsers.
- **Learning:** define a portable course/content schema and progress export before adding provider-specific adapters.
- **Personal:** establish local storage, privacy classes and export/backup behavior before synchronization.
- **Labs:** use isolated, reproducible examples with explicit resource and network limits.

For each catalog-only project, review canonical source, license, dependencies, maintenance status, security posture and overlap with existing tools. Import only when there is a concrete user journey and a maintainable scope.

## P3 — Release and maintenance

- Add reproducible package/release artifacts and checksums.
- Generate release notes from reviewed changes.
- Keep dependency updates automated and reviewable.
- Require green tests, license/provenance review and a security check before release.
- Record platform-specific verification separately; never infer Windows, Android or production readiness from Linux CI alone.

## Non-goals for this public repository

- Personal subscription or session-routing infrastructure
- Browser cookies, profiles, OAuth tokens or account exports
- Private workstation deployment manifests and internal service endpoints
- Unapproved private HLS traces or production data
- Unauthenticated remote control, public MCP endpoints or automatic privileged execution

## Definition of done

A feature is complete only when its source is present, its license is clear, tests cover the relevant behavior, the supported environment is stated, security/privacy boundaries are documented and the verification evidence refers to the exact commit.
