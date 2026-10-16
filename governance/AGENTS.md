# HLS FILE/FOLDER GOVERNANCE - mandatory for this workspace

> Policy authority: `policy/rules.json`; explanation: `policy/STRUCTURE_POLICY.md`.
> This file governs agents working **inside this repository**. For other repositories, install a copy at that repository's root or use the provided global instructions and CI guard. It does not automatically control every external agent or cloud app.

## Non-negotiable before any file/folder write

1. Resolve the intended project, task, content type, privacy level, root, and canonical source-of-truth. Do not infer access rights or creator identity from folder names.
2. Inventory existing relevant paths. Reuse or update an existing artifact when appropriate. Never create a sibling `v2`, `_new`, `_final`, `untitled` folder merely because retrieval was skipped.
3. Read nearest `README.md`, `PROJECT.md` and `AGENTS.md` (nearest policy + parent chain), then run the path checker. If target placement is ambiguous, write a read-only proposal in the Review Queue and request placement approval; do not invent a new top-level category.
4. A **new governed directory must be created together with `README.md`**, containing YAML frontmatter and purpose, owner/creator evidence, project id, parent id, and expected content. Every new project must also include `PROJECT.md` and `AGENTS.md`.
5. Every new binary/data/export artifact must get `<filename>.meta.md` with provenance, hash when available, source/license, project association and privacy. Code/config files need a README.md in their folder and meaningful descriptive paths; Markdown notes need frontmatter.
6. Names: stable project identity; use zero-padded index only within an existing numbered family; ISO dates `YYYY-MM-DD`; versions `vMAJOR.MINOR.PATCH` for releases; avoid empty/generic/doubled extensions, shell-unsafe and Windows-reserved names. Respect existing legacy schemes.
7. Record `created_by`, `agent_id`, `tool`, `source_ref`, `evidence`, `created`, `updated`, `privacy`, `status`. Use `unknown` when not verified. Creator inference is not authorship evidence.
8. Before commit/upload/release: run `python src/structure_guard.py validate --root . --strict` or targeted `--changed-path`; fail closed for new violations. Existing legacy violations are warnings until reviewed and baselined.
9. No rename/move/delete/share/permission changes or Google Drive replication without an explicit reviewed plan, consent, checksum and audit entry. Preserve originals and existing user-created structure.
10. Keep secrets, credentials, personal data, auth tokens and account exports out of public repos and plaintext cloud manifests. Consider obscured privacy in file names insufficient protection.

## Required write receipt

Include target absolute path, project id, reason, new vs existing, list of created `*.md`, classification, sidecar/provenance, test status, and whether cloud synchronization actually occurred. Do not claim PC or Drive writes without a tool-confirmed result.
