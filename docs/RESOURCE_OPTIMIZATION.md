# Resource and process optimization

**Status:** operating method and acceptance criteria. No private workstation inventory, process list, machine identifier or live resource measurement is published here.

## Objective

Reduce idle overhead and duplicate background services without trading away reliability, observability or recoverability. Optimize measured workload behavior rather than pursuing a lower process count as an end in itself.

## Inventory model

Collect a time-bounded snapshot containing:

- Process identity: PID, creation/start timestamp, parent identity and executable family
- Ownership: service manager, user session, application, container or WSL distribution
- CPU utilization, private/working-set memory, I/O and lifetime
- GPU/accelerator utilization and dedicated/shared memory where supported
- Port/socket ownership only in a local diagnostic report
- Restart policy, dependencies, health check, log destination and shutdown behavior

Group related child processes into one logical service. Treat a process as a separate worker only when it has its own lifecycle, lease and evidence record. Redact command-line secrets, usernames, local paths and network identifiers before exporting a report.

## Optimization sequence

1. **Measure:** take comparable idle and representative-load snapshots; record sample window and tool version.
2. **Attribute:** map processes to services, containers, WSL workloads, model servers and scheduled jobs.
3. **Classify:** identify duplicates, idle daemons, short-lived workers, model runtimes and essential OS processes.
4. **Consolidate:** prefer one supervised service with bounded worker pools over many unmanaged background processes.
5. **Right-size:** use lazy initialization, bounded queues, connection reuse, explicit shutdown and per-worker resource budgets.
6. **Migrate selectively:** choose Go or Rust only where the measured lifecycle, concurrency, memory or safety profile justifies it.
7. **Verify:** compare startup time, idle memory, peak memory, CPU, throughput, error rate and recovery against the baseline.
8. **Rollback:** preserve the previous executable/configuration and restore path until post-change checks pass.

## Language and runtime decision guide

| Workload | Default decision | Reason |
|---|---|---|
| Long-running supervisor, process collector, local API daemon | Evaluate Go first | Small deployable service, concurrency and native OS integration |
| Low-level parser, sandbox boundary or performance-critical utility | Evaluate Rust when justified | Memory safety and control over resource behavior |
| ML inference, dataset processing, evaluation libraries | Keep Python where ecosystem value dominates | Avoid rewriting model/data stacks without measured benefit |
| Web UI, registry API and frontend tooling | Keep TypeScript/Node where it fits | Existing ecosystem and API continuity |
| GPU/model runtime | Use the supported runtime | Moving orchestration code does not make GPU kernels faster |

No blanket Python/Node rewrite is approved. Migrations require a benchmark, compatibility review, test parity and rollback plan.

## Safety constraints

- Never terminate or restart processes automatically as a side effect of inventory.
- Never alter service startup, firewall, network, GPU allocation or storage layout without explicit approval.
- Do not infer process ownership from executable name alone.
- Avoid duplicate schedulers and competing heartbeat sources.
- Keep model loading separate from lightweight orchestration services.
- Apply back-pressure when memory, GPU memory or queue latency crosses a configured threshold.
- Keep native execution usable offline; Docker and WSL2 remain optional adapters.

## Success measures

Track idle and peak private memory, CPU utilization, startup/shutdown duration, worker throughput, p50/p95 task latency, crash/restart count, orphan-process count and recovery time. Report absolute values with their measurement window; do not claim improvement from process-count changes alone.