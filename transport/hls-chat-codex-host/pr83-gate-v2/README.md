# HLS PR83 Host Gate Transport Bundle

**Transport/handoff artifact only. This repository is not canonical HLS state.**

Canonical authorities remain `G:\Homelab`, Forgejo `homelab.git`, and the live HLS Control Plane.

This bundle is intentionally read-only. It turns the current first Bridge gate into a host-executable evidence collection step without promoting, merging, restarting, registering a worker, creating an execution, or mutating Forgejo.

## First host run

```powershell
.\Invoke-HlsPr83LiveGate.ps1 `
  -Repo "G:\Homelab" `
  -ControlPlaneBaseUrl "http://127.0.0.1:8090" `
  -Out "G:\Homelab\reports\HLS_PR83_LIVE_GATE_EVIDENCE.json"
```

The report captures the local candidate SHA/worktree state, live OpenAPI route discovery, observed `APR-PROMOTE-CP83` record fields without claiming execution authority, health probes, and `agent-runs` list evidence.

The collector does **not** promote anything. The observed approval record must be evaluated by the existing HLS promotion authority.

After a separately authorized promotion, rerun with two real query filters that are declared by the **live OpenAPI**, for example only if those names are actually present:

```powershell
.\Invoke-HlsPr83LiveGate.ps1 `
  -AgentRunsFilter "status=RUNNING","agent_id=<real-agent-id>"
```

Then feed the captured receipts into the existing PR83 Promotion Proof Attestor / Bridge Gate Reducer.
