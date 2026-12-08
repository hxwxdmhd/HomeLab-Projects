# HomeLab Projects · HLS product workspace

A public, modular workspace for independently usable tools and a shared project registry. The repository is a source and planning workspace; it is not a live homelab control plane or a deployment inventory.

**146 catalog entries are not 146 implemented apps.** Each entry states whether source is included. Existing projects stay independent until their APIs, data models and licenses have been compared.

## Current status

Snapshot from inspection of the public `main` branch on 2026-12-08:

- **5 product areas** and **146 catalog records**
- **2 source-imported Operations tools**: Compose Guardian and Restore Proof
- **144 catalog-only entries** awaiting source and license review
- **0 catalog entries marked runtime-verified**
- No unified frontend, persistent task store, production deployment or live account integrations

See the [roadmap](ROADMAP.md) and [verification record](docs/VERIFICATION.md) for scope and evidence.

## Products

| Product | Scope | Current implementation |
|---|---|---|
| Operations | Diagnosis, configuration, backup and release evidence | Registry API, Compose Guardian, Restore Proof |
| Knowledge | Chat exports, provenance and context | Catalog and roadmap |
| Learning | Offline courses, practice and progress | Catalog and roadmap |
| Personal | Projects, tasks and documents | Catalog and roadmap |
| Labs | AI, data, CAD and media experiments | Catalog and roadmap |

## Run

Node.js 22+ and npm:

~~~bash
npm ci
npm run check:catalog
npm test
npm run build
npm start
~~~

The API binds to loopback by default. Available endpoints include `GET /health`, `GET /health/version`, `GET /api/products`, `GET /api/projects`, `GET /api/projects/ADM-02` and `GET /api/workflows`.

Example filter: `/api/projects?product=operations&q=backup&limit=20`.

**Security note:** the API is read-only and currently has no authentication. Keep it on loopback; do not expose it to a LAN, VPN or the public internet.

Python 3.12+:

~~~bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
~~~

Individual MVP commands and limitations are documented under `mvps/`.

## Structure

- `catalog/`: sanitized project/product inventory.
- `packages/noxcore/`: Express API.
- `packages/product-platform/`: dependency-free registry and lifecycle validation.
- `mvps/`: independently usable Python tools with retained licenses.
- `tasks/`: task backlog covering catalog entries.
- `workflows/`: inactive lifecycle and manually initiated workflow contracts.
- `config/`: non-identifying example settings; live integrations disabled.
- `design/`: product journeys, design brief and visual-selection status.
- `docs/`: architecture, configuration, provenance and verification.

## Design status

Three visual directions are documented for selection. No finished unified frontend is claimed. See [design selection](design/SELECTION.md), [product strategy](docs/PRODUCT_STRATEGY.md) and [development plan](docs/DEV_PLAN.md).

## Public/private boundary

This public repository is for reusable source, neutral examples, synthetic fixtures and documentation. Treat project names, scopes and backlog titles as potentially sensitive too. Keep personal provider/session bridges, authentication material, browser profiles, cookies, tokens, account data, internal host or network identifiers, private control-plane traces, backups and personal exports in private storage. See [SECURITY.md](SECURITY.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

## License and provenance

The repository root is GPL-3.0. Imported components retain their own license files and notices. See [source provenance](docs/provenance/SOURCE_IMPORTS.md).
