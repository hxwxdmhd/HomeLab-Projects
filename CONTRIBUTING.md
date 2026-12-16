# Contributing

Thank you for helping improve HomeLab Projects.

## Project status is evidence-based

The catalog distinguishes source presence, planned work, tests and runtime verification. Do not mark a catalog entry as implemented or runtime-verified merely because a plan, issue, mockup, package archive or successful build exists.

The current workspace contains two imported Operations tools. The remaining catalog entries require source, license and implementation review before import.

## Before adding a project or source

1. Classify the project metadata as public or private before adding it; names, scopes and task titles can disclose private work.
2. Check for an existing public catalog entry and stable project ID.
3. Identify the canonical upstream source and pin the exact commit or release.
4. Review the license and retain required notices.
5. Compare APIs, data models, storage, authentication and tests before consolidating projects.
6. Use synthetic fixtures and neutral example configuration.
7. Document limitations and the exact verification performed.

Do not import private infrastructure, private account integrations, credentials, personal data or internal operational traces into this public repository.

## Development setup

Node.js 22+:

~~~bash
npm ci
npm run check:catalog
npm test
npm run build
~~~

Python 3.12+:

~~~bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
~~~

For an individual Python MVP, install its development extras from that MVP directory and run its own pytest, Ruff and mypy checks as documented in its pyproject.toml and README.

## Pull request checklist

- [ ] Scope is appropriate for this public repository.
- [ ] No secrets, private paths, personal data, hostnames, account-specific configuration or private project disclosures are included.
- [ ] Catalog names, scopes and backlog titles are safe for public release.
- [ ] New or imported source has a recorded origin, pinned revision and compatible license.
- [ ] Catalog and backlog records remain consistent.
- [ ] Tests and build commands were run; exact results are stated.
- [ ] Limitations are documented; plans are not presented as working integrations.
- [ ] Existing project histories and licenses are preserved.

Keep changes focused. Prefer working code, tests and precise evidence over large batches of status-only documentation.
