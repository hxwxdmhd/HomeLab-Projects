$ErrorActionPreference = "Stop"
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { throw "uv is required" }
uv lock
uv sync --all-extras --dev
