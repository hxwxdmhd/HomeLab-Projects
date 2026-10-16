# Development plan

## Implemented in this change

- Five product definitions and a sanitized 146-entry project catalog.
- Read-only registry, filtering, ID lookup and lifecycle validation.
- Two independent imported Operations MVPs.
- Per-project task backlog, manual lifecycle mechanisms and generic settings.
- CI definitions and verification instructions.

## Next slices

1. Select a visual direction and implement one responsive workspace screen.
2. Connect project list/detail to the registry; show evidence and next action without implying live health.
3. Add local report import, with explicit file selection and content limits.
4. Add persistent task storage and migration/restore tests.
5. Add Knowledge export-parser fixtures and Learning content schema adapters.
6. Evaluate canonical source for each remaining catalog entry before importing it.

No FastAPI/React template is installed. Earlier template recommendations were plans, not implementation evidence. Existing Express/TypeScript code is retained.
