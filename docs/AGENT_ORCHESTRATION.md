# Multi-agent orchestration contract

**Status:** design and integration plan. The public repository contains catalog entries and contracts, not a production multi-agent runtime.

## Roles

| Role | Responsibility | Permission default |
|---|---|---|
| Coordinator | Decompose a project request and maintain task state | Read/plan |
| Planner | Produce an implementation plan and acceptance criteria | Read/plan |
| Implementer | Change files within an assigned workspace | Scoped write after approval |
| Reviewer | Inspect diffs, risks and requirement coverage | Read-only |
| Verifier | Run declared tests and evaluate evidence | Allowlisted commands |
| Observer | Collect resource and health telemetry | Read-only |

Roles are logical capabilities. They need not map one-to-one to vendors, models or long-lived processes.

## Job lifecycle

~~~text
queued -> policy_check -> leased -> running
                         |          |
                         |          +-> checkpointed -> running
                         |          +-> awaiting_approval -> running
                         |          +-> verifying
                         |          +-> failed / cancelled / blocked
                         +-> rejected
verifying -> succeeded / failed / inconclusive
~~~

Every transition records actor, timestamp, reason and job ID. A retry creates a new attempt linked to the same logical job; it must not overwrite earlier evidence.

## Worker identity and liveness

A worker registration should contain:

- Stable agent ID and runtime instance ID
- Role, runtime backend and declared capabilities
- Process ID plus process start timestamp when available
- Container/WSL runtime identity when the host PID is not authoritative
- Heartbeat interval, lease expiry and last successful heartbeat
- Resource budget and current resource snapshot
- Model/provider capability reference, never a credential

Do not validate a worker solely by PID. PIDs can be reused, container namespaces differ, and a WSL process may not have a directly comparable host identity. Heartbeat acceptance must validate the registered runtime identity and lease, not merely the existence of a numeric PID.

## Scheduling and resource limits

- Default maximum: **10 concurrent workers**, configurable downward or upward only through an explicit policy change.
- Apply per-project and per-device quotas; reserve capacity for the coordinator and verifier.
- Use leases with bounded expiry, cancellation and idempotency keys.
- Use exponential backoff with a finite retry budget; never retry destructive actions automatically.
- Prioritize verification and recovery over launching additional workers when resource pressure is high.
- Queue tasks while a device is offline; do not silently reroute private data to a cloud provider.
- Separate simulated workers from real processes in both UI and evidence.

## Model/provider routing

Route by declared capability and policy, not by brand preference alone. Candidate signals include task type, tool-calling support, context capacity, modality, privacy class, local/cloud locality, latency, cost budget, availability and recent task success.

A provider adapter advertises capabilities and references an external secret source. It does not expose session cookies, browser profiles, subscription state or provider credentials to the scheduler. Fallback must preserve the same privacy and approval constraints as the primary route.

## Multi-device execution

A device registers an opaque device ID, platform, architecture, available backends, capabilities and resource capacity. Dispatch is allowed only when the job's target, data classification and required capabilities match the enrolled device. Device enrollment and identity checks must never be bypassed.

## Human approval gates

Require approval before: writing outside a temporary workspace; changing service or network configuration; installing/updating software; deploying to a production target; sending external messages; accessing account credentials; incurring paid usage; or deleting/migrating data.

## Required tests

1. Worker crash, missed heartbeat, lease expiry and safe requeue.
2. PID reuse and runtime-instance mismatch.
3. Docker/WSL2/native identity mapping.
4. Duplicate dispatch and idempotent retry.
5. Cancellation during a running task.
6. Ten-worker load with a reserved verifier slot.
7. Resource-pressure throttling and offline device behavior.
8. Simulated-versus-real evidence separation.
9. Provider fallback blocked when privacy or capability requirements differ.