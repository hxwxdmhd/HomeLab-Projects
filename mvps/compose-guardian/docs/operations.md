# Operations

## Installation

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
```

On PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e '.[dev]'
```

## Validation

```bash
ruff check src tests
pytest
python -m compileall -q src
```

An optional type-check pass is available with `mypy src`.

## Release

1. Update `CHANGELOG.md` and version metadata.
2. Run the full validation suite.
3. Create a signed tag where available.
4. Build with `python -m build`.
5. Publish the source release and checksums.
