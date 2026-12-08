# Local-first control-plane architecture

**Status:** public reference architecture, recorded 2026-12-08. This is a design contract, not a claim that the complete control plane is implemented or deployed.

## Purpose

Provide one coherent model for projects, tasks, agents, models, provider capabilities, execution devices, resource budgets and verifiable results. Keep individual tools independently usable. Share contracts and evidence formats before sharing runtime code.

## Current repository boundary

The public repository currently contains a read-only Express/TypeScript registry API, a dependency-light project platform, two imported Operations MVPs, catalog/task metadata and declarative workflows. It does **not** contain a native agent supervisor, durable execution queue, authenticated control API, unified frontend, live provider adapter or remote device controller.

Implementations maintained elsewhere are not silently imported or represented as part of this repository. This document defines the public interfaces they may implement.

## Logical components

~~~text
Workspace UI
    |
    v
Project Registry ---- Evidence Index
    |
    v
Control Plane / Scheduler
    |             \
    v              v
Agent Runtime    Policy & Approval Gate
    |
    v
Execution Adapter
    |
    +-- Native OS
    +-- Docker (optional)
    +-- WSL2 (optional)
    +-- Remote device (explicitly enrolled)
    |
    v
Device telemetry + Evidence ledger

Model/Provider adapters are selected by declared capabilities, not hard-coded product names.
~~~

### 1. Project registry

Owns stable project/task IDs, product boundaries, dependencies, source references, lifecycle state and next actions. Catalog state is not runtime health. The registry must remain readable without starting agents or contacting providers.

### 2. Control plane and scheduler

Owns task admission, policy checks, worker leases, concurrency, cancellation, retry policy and checkpoints. It is the only component allowed to dispatch work. A default ceiling of **10 concurrent workers** is a safety limit, not a target to saturate.

### 3. Agent runtime

Runs role-scoped workers behind a model-independent interface. Agents declare capabilities and resource requirements. A process ID alone is not a stable identity: pair it with process start time and a runtime instance ID, and use container/WSL identity where appropriate.

### 4. Execution adapters

Expose a common contract while retaining platform-specific implementations. Native OS execution is the first-class local target. Docker and WSL2 are optional adapters, not mandatory dependencies. Remote devices require explicit enrollment, scoped capabilities and an auditable trust relationship.

### 5. Model and provider adapters

Expose capability metadata such as text, vision, audio, tool calling, context limits, streaming, locality, privacy class, latency and quota. Credentials remain outside the repository and outside ordinary job/evidence records. Provider availability or account-session routing is not a public feature of this project.

### 6. Telemetry and evidence

Separate operational telemetry from durable evidence. Telemetry describes current resource use; evidence proves what a particular job did, against which source and inputs, with which checks and result. Synthetic, simulated, historical and real execution must be labelled separately.

### 7. User interface

The UI is a client of the registry and control plane, not a source of truth. It should show projects, worker state, model capability, device health, resource pressure, approvals and evidence without implying that catalog entries are live services.

## Runtime and storage decisions

- Prefer a native, long-running Go service for the cross-platform control/supervisor boundary and Windows-native process/device integration.
- Keep the existing Express/TypeScript API for the current registry until a measured migration decision is approved; do not rewrite it merely for language uniformity.
- Retain Python for ML, evaluation, data processing and ecosystems where its libraries are material.
- Use Rust for isolated low-level components when memory safety, parser hardening or measured throughput justifies the added maintenance cost.
- Start with a local durable store (SQLite with WAL is a candidate) for a single-device control plane. Multi-device concurrency may require a separate database after consistency and recovery tests.
- Expose versioned REST/OpenAPI for resource-oriented APIs, WebSocket events for live state and MCP/JSON-RPC only for explicitly scoped tool interfaces.
- Keep the service useful offline. Cloud models and remote devices are optional capabilities, never boot prerequisites.

These are target decisions; no storage engine, transport or service migration is claimed complete by this document.

## Trust boundaries

1. Default to loopback, read-only inspection and dry-run.
2. Enforce per-project path roots and action allowlists at the execution adapter.
3. Require explicit human approval for writes, deployments, external messages, spending, credential changes and destructive operations.
4. Never bypass device identity, OS authorization or an approval gate to make a task succeed.
5. Keep credentials in an external secret store or process environment. Never serialize secrets, cookies, browser state or provider sessions into job records.
6. Redact personal data, private paths, hostnames, addresses and tokens before producing shareable evidence.
7. Do not expose unauthenticated control APIs, MCP endpoints or remote execution to a LAN or the public internet.

## Acceptance gates

A control-plane implementation is not ready until it has: versioned contracts; authenticated local control; explicit capabilities; bounded queues; lease/heartbeat recovery; cancellation; idempotency; process identity that survives Docker/WSL differences; audit/evidence records; synthetic and real test separation; and documented rollback.