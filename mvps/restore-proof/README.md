# Restore Proof

[![CI](https://img.shields.io/badge/CI-GitHub%20%2B%20Forgejo-blue)](#validation) [![Python](https://img.shields.io/badge/Python-3.12%2B-blue)](pyproject.toml) [![License](https://img.shields.io/badge/License-Apache--2.0-green)](LICENSE)

Proves that a backup can be restored, not merely that a backup job completed.

## Why this exists

A green backup job is not evidence of recoverability. Restore Proof performs bounded, isolated restoration tests and records integrity, timing, provenance, and cleanup results.

## Capabilities

- Create and verify SHA-256 file manifests
- Safely extract ZIP archives with traversal and symlink rejection
- Run SQLite integrity checks and required-table assertions in read-only mode
- Measure restore duration and record evidence
- Produce deterministic JSON reports suitable for scheduled validation

## Safety model

Restores occur in a temporary directory unless an explicit empty destination is supplied. Archive entries are normalized and rejected when they escape the restore root. Existing destinations are never overwritten.

## Quick start

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
restore-proof create-manifest examples/sample-data --output manifest.json
restore-proof verify-files examples/sample-data --manifest manifest.json --output report.json
```

PowerShell activation:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e '.[dev]'
restore-proof create-manifest examples/sample-data --output manifest.json
restore-proof verify-files examples/sample-data --manifest manifest.json --output report.json
```

## Output contract

The canonical output is JSON and includes the tool version, UTC timestamp, input provenance, findings, severity, status, and explicit limitations. Human-readable output is derived from the same object.

## Validation

```bash
ruff check src tests
pytest
python -m compileall -q src
```

An optional type-check pass is available with `mypy src`.

## Repository map

```text
src/         implementation
tests/       unit and integration tests
examples/    synthetic, non-sensitive input
schemas/     machine-readable report contracts
docs/        architecture, security, and operations
scripts/     platform adapters and helpers
```

## Scope limits

The initial release validates files, ZIP archives, and SQLite. PostgreSQL, Restic, Borg, VSS, and application-specific transactional checks are roadmap adapters.

## License

Apache-2.0
