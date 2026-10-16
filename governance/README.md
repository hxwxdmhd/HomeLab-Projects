---
id: folder:hls_structure_governance:root
type: folder
project_id: hls_structure_governance
parent: local-package
owner: unknown
created_by: assistant_gpt6
agent_id: chatgpt
tool: build_artifact
source_ref: current_conversation
created: 2026-10-16
updated: 2026-10-16
privacy: PRIVATE
status: ACTIVE
tags: [area/governance, type/project]
---
# HLS Structure Governance v1.0

A fail-closed *new-write* guard: validate project/folder Markdown, attach data/file provenance, produce inventory/cleanup proposals, no automatic deletion/moves.

## Installation and dry-run

Copy package to a private development directory. On Windows PowerShell:

```powershell
py -3 src/structure_guard.py scan --root 'G:\Homelab'
py -3 src/structure_guard.py bootstrap --root 'G:\Homelab\my-project' --project-id my_project
py -3 src/structure_guard.py bootstrap --root 'G:\Homelab\my-project' --project-id my_project --apply
py -3 src/structure_guard.py mkdir --root 'G:\Homelab\my-project' --relative '01_Source' --project-id my_project --apply
py -3 src/structure_guard.py validate --root 'G:\Homelab\my-project' --strict
```

**Critical:** this does not install global control over ChatGPT, Claude, Gemini or Windows. Copy the relevant instruction files to each active repo and register its validator as Git pre-commit and CI, and route agent-generated file writes through it. Existing legacy files: run read-only scan, review proposals, add project markers only by explicit opt-in.

## Project policy and evidence

- [`AGENTS.md`](AGENTS.md): agent contract.
- [`policy/STRUCTURE_POLICY.md`](policy/STRUCTURE_POLICY.md): normative conventions.
- [`policy/rules.json`](policy/rules.json): machine-readable validation settings.
- [`docs/DRIVE_AUDIT.md`](docs/DRIVE_AUDIT.md): verified sampled Drive structure & ambiguities.
- [`docs/CLEANUP_REVIEW.csv`](docs/CLEANUP_REVIEW.csv): proposed cleanup queue (unapproved).
- [`src/structure_guard.py`](src/structure_guard.py): local dry-run first path guard.
- `templates/*`: MD template files with Obsidian frontmatter.

## Limitations

The Drive scan only sampled accessible folders; author attribution and full local drive state are unknown. The validator covers explicitly routed file writes, committed Git changes and locally scanned folders; bypasses through Explorer, cloud UI or independent agents require separate integrations or a controlled write gateway. No Google Drive file movements, account-wide policy changes, or remote machine access were performed.
