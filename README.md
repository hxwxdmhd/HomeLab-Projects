# HomeLab Projects · HLS product workspace

A modular workspace for independently usable tools and a shared project registry. Current scope: a NoxCore API, a five-product catalog, two imported Python MVPs, lifecycle/task specifications and local-only demo configuration.

**146 catalog entries are not 146 implemented apps.** Each entry states whether source is included. Existing projects stay independent until their APIs, data models and licenses have been compared.

## Selected work samples | Ausgewählte Arbeitsproben

For readers interested in business process automation, application integration and maintainable AI-assisted engineering:

| Work sample | What it demonstrates | Evidence / limits |
| --- | --- | --- |
| [CaseRouter](showcase/caserouter/) | Business inquiry routing for operations, HR and sales in n8n | [Native execution receipt](showcase/caserouter/VERIFICATION.md): 10 synthetic cases passed; rule-based, no real CRM or AI calls |
| [NoxCore registry API](packages/noxcore/) | Existing application integration and project lifecycle data | Local read-only API; run and test instructions below |
| [Independent MVPs](mvps/) | Small operational tools and source reuse | Component-specific instructions and limits; not a unified production platform |
| [NEXUS research](https://github.com/hxwxdmhd/nexus-ai-safety-research) | Research methodology, evidence and evaluation | Separate public research project; hypotheses are not findings |

**Maintainer:** Hewaad Kevin Mohammad. AI-assisted development and documentation; project decisions and human acceptance are distinguished from generated changes. The CaseRouter public slice was prepared on 2026-12-16; it is not a customer deployment.

## Products

| Product | Scope | Current implementation |
|---|---|---|
| Operations | Diagnosis, configuration, backup and release evidence | Registry API, Compose Guardian, Restore Proof |
| Knowledge | Chat exports, provenance and context | Catalog and roadmap |
| Learning | Offline courses, practice and progress | Catalog and roadmap |
| Personal | Projects, tasks and documents | Catalog and roadmap |
| Labs | AI, data, CAD and media experiments | Catalog and roadmap |

## Run

Node.js 22+ and npm: `npm ci`, `npm test`, `npm run build`, `npm start`.
The API binds to loopback by default. `GET /health`, `/health/version`, `/api/products`, `/api/projects`, `/api/projects/ADM-02` and `/api/workflows` are available. Example filter: `/api/projects?product=operations&q=backup&limit=20`. The API is read-only and intended for local development, without authentication or live integrations.

Python 3.12+: `python -m pip install -r requirements-dev.txt`, then `python -m unittest discover -s tests -v`. Individual MVP commands and limitations are documented under `mvps/`.

## Structure

- `catalog/`: sanitized project/product inventory.
- `packages/noxcore/`: Express API and existing echo plugin.
- `packages/product-platform/`: dependency-free registry and lifecycle validation.
- `mvps/`: independently usable Python tools with retained licenses.
- `tasks/`: task backlog covering all catalog entries.
- `workflows/`: lifecycle and manually initiated workflow contracts.
- `config/`: non-identifying example settings; live integrations disabled.
- `design/`: product journeys, design brief and visual-selection status.
- `docs/`: architecture, configuration, provenance and verification.

## Design status

Three visual directions are being prepared for selection. No finished unified frontend, account synchronization, production deployment or remote workstation connection is claimed. See [product strategy](docs/PRODUCT_STRATEGY.md), [development plan](docs/DEV_PLAN.md) and [configuration](docs/CONFIG.md).

Existing root GPL-3.0 and imported component licenses apply; see [source provenance](docs/provenance/SOURCE_IMPORTS.md).
