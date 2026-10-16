#!/usr/bin/env sh
set -eu
command -v uv >/dev/null 2>&1 || { echo "uv is required" >&2; exit 2; }
uv lock
uv sync --all-extras --dev
