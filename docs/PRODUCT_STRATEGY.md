# One workspace, five independently usable products

Use one catalog, shared identifiers, evidence vocabulary and navigation model. Keep product data boundaries independent. Products can later share a frontend shell; individual tools remain usable by CLI or API without that shell.

Operations is the first vertical slice: choose a project → inspect evidence → run a read-only diagnostic → export a report. Knowledge imports an official export locally; Learning imports one course and exports progress; Personal tracks one task; Labs executes isolated reproducible examples. The latter four are planned, not implemented here.

## Merge policy

Consolidate aliases and shared schemas first. Compare source hashes, entrypoints, storage/migrations, APIs, authentication, licensing and tests before merging runtime code. Preserve original project histories and a rollback path. Similar names, screenshots or historic test counts are insufficient.

| Cluster | Recommended boundary |
|---|---|
| HICF / Context Hub / Context Fabric | Shared import/provenance library; independent adapters |
| Apex / course portals / SysAdmin Reboot | Shared content schema; separate Android/web clients |
| OperatorOS / CareerOS / LocalDesk | Shared project/task identifiers; private-domain modules |
| NoxPanel variants | Source diff first; no automatic replacement by version/name |
| BuildProof / Foundry / ProjectHub | Shared project/evidence contracts; separate job runner |
| CAD / gaming / provider experiments | Optional isolated Labs packages |

## Release boundaries

Default configuration uses loopback, local folders and no provider/account credentials. Real integrations, background execution, account sync and deployment require concrete adapters and their own evidence. Catalog status must never be shown as service health.
