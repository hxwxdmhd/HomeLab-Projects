# HomeLab Projects · HLS product workspace

A public, modular workspace for independently usable tools and a shared project registry. The repository is a source and planning workspace; it is not a live homelab control plane or deployment inventory.

**Catalog entries are not implemented applications.** Every entry records whether source is actually included.

## Current repository status

Snapshot of the public main branch and this planning branch, 2026-12-08:

- **5 product areas** and **147 catalog records**
- **3 source-present Operations tools**: Compose Guardian, Restore Proof and Resource Inventory
- **144 catalog-only entries** awaiting source and license review
- **0 catalog entries marked runtime-verified**
- Existing read-only NoxCore Express/TypeScript API and dependency-light registry
- No production control plane, authenticated execution API, persistent job queue or unified frontend

This branch adds a public reference architecture and versioned contracts for local-first orchestration. These are design artifacts, not a deployed agent runtime. See the roadmap, architecture, integration map and verification record.

## Product areas

| Product | Scope | Current source |
|---|---|---|
| Operations | Diagnosis, configuration, backup, resource review and evidence | Registry API, Compose Guardian, Restore Proof, Resource Inventory |
| Knowledge | User-controlled exports, sources and context provenance | Catalog only |
| Learning | Offline learning, practice and portable progress | Catalog only |
| Personal | Private-first project, task and document organization | Catalog only |
| Labs | Isolated AI, agent, data, CAD and media experiments | Catalog only |

## Local development

Node.js 22+ and npm:

~~~bash
npm ci
npm run check:catalog
npm test
npm run build
npm start
~~~

The API binds to loopback by default. Available endpoints include GET /health, /health/version, /api/products, /api/projects, /api/projects/ADM-02 and /api/workflows.

Example filter: /api/projects?product=operations&q=backup&limit=20.

**Security:** the API is read-only and currently has no authentication. Keep it on loopback; do not expose it to a LAN, VPN or the public internet.

Python 3.12+:

~~~bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
~~~

The Python test suite includes contract/example checks, archive and Compose regression tests, and synthetic resource-inventory tests. See the commit-specific verification record.

## Architecture and engineering standards

- docs/ARCHITECTURE.md — local-first control-plane architecture
- docs/AGENT_ORCHESTRATION.md — multi-agent orchestration
- docs/RESOURCE_OPTIMIZATION.md — resource and process optimization
- docs/ENGINEERING_EVIDENCE.md — execution and evidence standard
- docs/PROJECT_INTEGRATION_MAP.md — project integration map
- contracts/README.md — public JSON contracts

## Repository structure

- catalog/: sanitized product/project inventory
- contracts/: versioned job, agent, device, provider-capability and evidence schemas
- packages/noxcore/: Express/TypeScript registry API
- packages/product-platform/: dependency-light registry and lifecycle validation
- mvps/: independently usable Python tools with retained licenses
- tasks/: task backlog covering catalog entries
- workflows/: inactive lifecycle and orchestration workflow contracts
- config/: non-identifying example settings; live integrations disabled
- design/: product journeys, design brief and visual-selection status
- docs/: architecture, integration, configuration, provenance and verification

## Public/private boundary

This repository is for reusable source, neutral interfaces, synthetic fixtures and documentation. Do not publish private provider/session routing, subscription bridges, browser state, credentials, personal account exports, internal host/network inventories, private evaluation data, customer information or production deployment manifests. See SECURITY.md and CONTRIBUTING.md.

Private implementations may inform generic contracts, but their source, host configuration, logs and deployment state are not copied here.

## Open-source core and extensions

The public core is independently usable under its existing licenses. Optional commercial products, managed services and proprietary integrations are developed separately. No commercial feature is promised to exist merely because it appears in a plan. See [edition boundaries](docs/EDITIONS.md).

## License and provenance

The repository root is GPL-3.0. Imported components retain their own license files and notices. See docs/provenance/SOURCE_IMPORTS.md.