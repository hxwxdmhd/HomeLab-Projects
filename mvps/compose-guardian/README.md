# Compose Guardian

[![CI](https://img.shields.io/badge/CI-GitHub%20%2B%20Forgejo-blue)](#validation) [![Python](https://img.shields.io/badge/Python-3.12%2B-blue)](pyproject.toml) [![License](https://img.shields.io/badge/License-Apache--2.0-green)](LICENSE)

Audits Docker Compose services for high-impact security and operational gaps and emits JSON, Markdown, or SARIF.

## Why this exists

Small self-hosted environments often lack Kubernetes policy engines but still need repeatable review of ports, privileges, secrets, health checks, persistence, and resource limits.

## Capabilities

- Twenty deterministic Compose security and reliability checks
- Service-scoped evidence and remediation guidance
- JSON, Markdown, and SARIF output for local use and CI
- Secret-name detection without reading external secret values
- Strict parsing and clear unsupported-construct warnings

## Safety model

The scanner never starts containers, resolves environment files, pulls images, or contacts registries. It parses only the selected Compose document.

## Quick start

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
compose-guardian scan examples/compose.insecure.yml --format markdown --output report.md
```

PowerShell activation:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e '.[dev]'
compose-guardian scan examples/compose.insecure.yml --format markdown --output report.md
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

Image vulnerability scanning and runtime inspection are intentionally out of scope. The tool complements, rather than replaces, image scanners and Docker Bench.

## License

Apache-2.0
