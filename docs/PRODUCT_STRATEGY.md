# One workspace, five independently usable products

Use one catalog, shared identifiers, versioned execution contracts, evidence vocabulary and navigation model. Keep product data boundaries independent. Individual tools remain usable through CLI or API without the workspace shell.

## Shared platform

The common platform is intentionally layered:

1. Project registry: projects, tasks, dependencies and lifecycle.
2. Control plane: scheduling, leases, checkpoints, cancellation and approvals.
3. Agent runtime: role-based planner, implementer, reviewer, verifier and observer workers.
4. Execution adapters: native first, optional Docker/WSL2, explicitly enrolled remote devices.
5. Capability router: model/provider metadata and policy-aware selection without storing credentials.
6. Telemetry: process, CPU, memory, GPU, queue and task measurements.
7. Evidence ledger: source hashes, commands, results, artifacts and provenance.
8. Workspace UI: project, task, device, agent and evidence views.

The public repo defines these interfaces and sample contracts. It does not contain a production control plane or private integration source.

## Product boundaries

| Product | Responsibility | Data boundary |
|---|---|---|
| Operations | Diagnostics, configuration, backup, resource review and execution evidence | Local and user-selected artifacts |
| Knowledge | Source imports, conversation/export provenance and portable context | Explicit user-selected exports; redacted |
| Learning | Course content, exercises and progress | Portable course/progress formats |
| Personal | Projects, tasks and documents | Private by default; synthetic public fixtures |
| Labs | AI, agents, data, CAD and media experiments | Isolated, bounded and reproducible |

## Integration policy

Share contracts and fixtures before merging runtime code. Compare source hashes, entrypoints, APIs, data models, storage/migrations, authentication, licensing, tests and rollback before consolidating projects.

| Cluster | Shared contract | Keep independent |
|---|---|---|
| Registry / workspace | Project and task IDs | Product-specific UI modules |
| Control / agents / execution | Job, agent, device and policy contracts | Scheduler, worker runtime and OS adapter |
| Build / artifact tools | Hash manifest, plan, report and provenance | Build executor and artifact store |
| Evaluation / benchmarks | Dataset, judgment and benchmark record | Evaluator/model implementations |
| Provider capabilities | Capability, privacy and quota metadata | Provider clients and credentials |
| Context / knowledge | Export schema, provenance and redaction | Source-specific importers |

Do not merge applications solely because names, screenshots or historical test counts overlap.

## Release boundaries

Default configuration is local-first, read-only and disabled for live integrations. Native execution is first-class; Docker/WSL2 and remote devices are optional. Real integrations, background execution, account synchronization and deployment require concrete adapters, threat models, approvals and independent evidence.

Private provider/session routing, subscription bridges, browser state, credentials and personal exports remain outside this public repository. Catalog status must never be shown as service health.