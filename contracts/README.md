# Public execution contracts

These JSON Schemas define portable, provider-neutral contracts for the local-first architecture.

| Schema | Purpose |
|---|---|
| job.schema.json | A project-scoped request and its execution policy |
| agent.schema.json | Agent role, runtime identity, heartbeat and resource budget |
| device.schema.json | Opaque device capabilities and resource capacity |
| evidence.schema.json | Source-bound result and artifact provenance |
| provider-capability.schema.json | Model/provider capabilities without credentials or endpoints |

Examples under examples/ are synthetic. They do not identify a real device, account, model provider or deployment.

## Compatibility rules

- Schema version is explicit; incompatible changes require a new version.
- Unknown fields are rejected by default.
- IDs are opaque and stable within their declared scope.
- Process identity uses runtime instance ID and start time, not PID alone.
- Worker limits are bounded; the example ceiling is ten.
- Evidence records use artifact IDs and hashes, not absolute local paths.
- Provider records describe capabilities only. Secrets, tokens, cookies, browser sessions, subscription state and endpoint credentials are never schema fields.

These schemas are design artifacts. The current NoxCore API does not yet consume or enforce them.