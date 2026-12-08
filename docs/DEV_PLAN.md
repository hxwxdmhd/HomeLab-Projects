# Development plan

## Implemented in the public repository

- Five product definitions and a project catalog.
- Read-only NoxCore Express/TypeScript API.
- Dependency-light registry, filtering, ID lookup and lifecycle validation.
- Two independent imported Operations MVPs: Compose Guardian and Restore Proof.
- Per-project task backlog, declarative lifecycle workflow and local-only example configuration.
- Existing Node and Python test suites and GitHub Actions workflow definition.

## Recorded in the 2026-12-08 planning update

- Local-first control-plane reference architecture.
- Role-based multi-agent scheduling and worker identity contract.
- Resource/process inventory and selective Go/Rust migration criteria.
- Shared execution/evidence and model-benchmark requirements.
- Five versioned JSON Schemas with synthetic examples.
- Dependency map linking registry, orchestration, execution, telemetry, build proof, evaluation and context products.
- One new catalog item for a resource/process supervisor.

These are public plans and contracts. They do not mean a native supervisor, agent runtime, UI, persistence layer, provider adapter or live device integration has been implemented.

## Priority implementation slices

1. **Trust and CI:** resolve hosted workflow failure; harden imported archive/filesystem tools; review existing public refs for private disclosures.
2. **Contract validation:** validate schemas and synthetic examples in CI; define compatibility/versioning rules.
3. **Control-plane prototype:** local authenticated supervisor, SQLite/WAL candidate, queue/lease/heartbeat/checkpoint/cancel semantics and approval gate.
4. **Native execution and telemetry:** process identity, device capability registration, resource snapshots, path/action allowlists and safe shutdown.
5. **Evidence and quality:** join plan, execution, progress, artifact hashes, JSON/JUnit and reproducible benchmark records.
6. **Workspace UI:** select one design direction and implement project/task/evidence flow against real registry data.
7. **Product adapters:** Knowledge, Learning, Personal and Labs after schema, privacy and source/license review.

## Engineering decisions

- Go is the first candidate for a native long-running supervisor and process/device collectors.
- Python remains appropriate for ML inference, dataset and evaluation workloads.
- TypeScript remains appropriate for the current web API and UI.
- Rust is reserved for isolated components where measured performance or memory-safety needs justify it.
- Native local execution is the default target; Docker/WSL2 are optional.
- The worker concurrency ceiling defaults to ten.
- No blanket rewrite, automatic process termination or unapproved production write is part of this plan.

No FastAPI/React stack is installed. The frontend and visual direction remain unselected.