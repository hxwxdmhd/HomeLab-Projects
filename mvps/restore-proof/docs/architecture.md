# Architecture

## Components

- `core.py`: hashing, manifests, safe restore, SQLite verification
- `cli.py`: explicit subcommands and exit codes

## Data flow

Backup input → isolation and structural validation → restore → integrity assertions → cleanup → proof report.

## Design constraints

- Local-first operation
- Structured JSON as the canonical machine interface
- Human-readable Markdown or HTML as a derived view
- Deterministic behavior for the same inputs
- No hidden remote telemetry
- Read-only or dry-run default
