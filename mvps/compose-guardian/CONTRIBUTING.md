# Contributing

1. Create a focused branch.
2. Add or update tests for every behavior change.
3. Keep default execution read-only or dry-run.
4. Never commit credentials, production logs, customer data, or live infrastructure exports.
5. Run `python -m pip install -e '.[dev]'`, `ruff check src tests`, `pytest`, and `python -m compileall -q src` before opening a pull request.
6. Document security-relevant changes in `CHANGELOG.md` and `THREAT_MODEL.md`.
