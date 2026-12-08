# Frontend and template decision record

## Verified baseline

- NoxCore is an Express/TypeScript API.
- The product registry is a dependency-light CommonJS package.
- No React, Next.js, FastAPI or other frontend framework is installed in the current main branch.
- No unified frontend has been implemented.
- The visual direction remains unselected; see [design selection](../design/SELECTION.md).

## Decision status

No frontend framework or dashboard template has been selected. Earlier template recommendations were exploratory notes; they do not describe the current implementation or establish a committed technology stack.

Do not add a large frontend framework or a paid template solely to match an old recommendation. First select one of the documented user journeys and visual directions, then compare candidate approaches against the criteria below.

## Evaluation criteria

1. Works with the existing HTTP API and TypeScript contracts.
2. Accessible keyboard navigation, visible focus, readable status and responsive layouts.
3. Local-first operation without a required cloud account.
4. Small, maintainable dependency footprint and reproducible builds.
5. Testable loading, empty, blocked, failed and verified states.
6. Clear separation between catalog metadata and live runtime evidence.
7. License compatibility and a sustainable maintenance path.

## Next decision

Select one concept in design/SELECTION.md. Build only the first project-list and evidence-detail journey, using real catalog records and clearly marked synthetic evidence. Record the framework decision and trade-offs before adding dependencies.
