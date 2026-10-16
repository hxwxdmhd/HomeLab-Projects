# HomeLab Projects · HLS product workspace

A modular workspace for independently usable tools and a shared project registry. Current scope: a NoxCore API, a five-product catalog, two imported Python MVPs, lifecycle/task specifications and local-only demo configuration.

**146 catalog entries are not 146 implemented apps.** Each entry states whether source is included. Existing projects stay independent until their APIs, data models and licenses have been compared.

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
