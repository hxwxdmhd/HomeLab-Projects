# Architecture

## Components

- `rules.py`: typed findings and deterministic policy checks
- `formats.py`: JSON, Markdown, and SARIF renderers
- `cli.py`: scan interface

## Data flow

Compose YAML → normalized service map → independent rules → severity aggregation → selected report format.

## Design constraints

- Local-first operation
- Structured JSON as the canonical machine interface
- Human-readable Markdown or HTML as a derived view
- Deterministic behavior for the same inputs
- No hidden remote telemetry
- Read-only or dry-run default
