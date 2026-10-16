# HLS file/folder governance standard v1.0

## Control plane / scope

This is the canonical, versioned **structure policy**, not an override of an existing user-maintained hierarchy. Enforce by layers: (1) project root `AGENTS.md` / `CLAUDE.md` / `GEMINI.md`; (2) `README.md` + `PROJECT.md` in project/folder; (3) `structure_guard.py` on write paths; (4) pre-commit/CI; (5) Google Drive gateway preflight/receipt. Prompts alone are not an access-control mechanism. A remote AI cannot be forced to obey merely because this package is present somewhere else.

## Priority (most authoritative first)

1. Explicit user instruction for a concrete task; security and privacy constraints always apply.
2. Verified existing project/Drive/Obsidian structure and its local policy.
3. Versioned `AGENTS.md`, `PROJECT.md`, `README.md` along directory hierarchy.
4. Central schema `policy/rules.json`.
5. Proposed defaults below, only for newly provisioned projects.

## Observed root categories (do not rename as part of this policy)

`000_Administration`, `001_Bewerbungsunterlagen`, `002_Backup`, `003_Privat`, `004_Media`, `005_Software`, `006_Unsortiert`, `007_Technik`, `008_Projects`, `009_Vertraulich`, `010_Vorlagen`. Preserve established `007_Technik/004_Software/{000_Repository_Control,001_OS_Boot_Recovery,...,021_Installer_Store,090_Legacy_Import_Staging,099_Archive_Deprecated}`. CareerOS_Obsidian_Vault uses `00_HOME`, `01_Daily`, `02_Projects`, `03_Tasks`, `04_Decisions`, `05_Notes`, `06_Logs`, `07_Profile`, `08_Templates`, `90_Attachments`, `99_Meta`.

## New software project template (optional folders activated only when used)

```
Project_Slug/
  AGENTS.md              # agent instructions, project-specific
  README.md              # intro, status, purpose, links
  PROJECT.md             # unique id, owner, canonical home, privacy
  INDEX.md               # navigation and wiki-links when useful
  00_Governance/README.md
  01_Source/README.md
  02_Documentation/README.md
  03_Tests/README.md
  04_Assets/README.md
  05_Releases/README.md
  06_Evidence/README.md
  07_Integrations/README.md
  90_Review_Queue/README.md
  99_Archive/README.md
```

Do **not** create empty folders by default: minimal valid root has `AGENTS.md`, `README.md`, `PROJECT.md`; create a numbered child and its README atomically when first needed. Existing project layouts remain valid and must not be transplanted to this template automatically.

## Naming conventions

- Root category: existing `NNN_Label` with an immutable category identifier.
- Local project: stable readable slug such as `HLS_DataHub_GoogleBridge`, not a mutable release name. One project ID, aliases via mapping, not duplicate folders.
- Subfolders: `NN_Function` (00-99) only when siblings follow a numbered collection. Otherwise descriptive `snake_case` / `Pascal_Words` as established; preserve exact local convention for subsequent siblings.
- Documents: `{YYYY-MM-DD}_{Area}_{Topic}_{Type}_v{major.minor}.md` for dated records; long-lived controls keep conventional names (`AGENTS.md`, `PROJECT.md`, `README.md`, `INDEX.md`, `CHANGELOG.md`, `DECISIONS.md`).
- Software versions: `vMAJOR.MINOR.PATCH` for releases; avoid names such as `final_FINAL_v8_new`.
- Binary and dataset file: stable descriptive basename + extension, plus `<name>.<ext>.meta.md`.
- Case and characters: prefer ASCII, underscore/hyphen, no trailing dots/spaces, no Windows reserved names (`CON`, `PRN`, `AUX`, `NUL`, `COM1` etc), no `:` `?` `*` `<` `>` `|` `\\` `"`; keep names concise and path budget sensible (target under 240 chars for portability).
- Existing ISO/datasets/chat exports are handled as immutably sourced artifacts with provenance and storage/retention metadata. Do not replace originals.

## Mandatory Markdown association

- All **new governed folders**: a valid `README.md` with YAML frontmatter. Root project additionally `PROJECT.md`, `AGENTS.md`.
- All **new MD knowledge notes**: Obsidian-compatible YAML frontmatter (`id`, `type`, `status`, `created`, `updated`, `tags`, `parent`, `project_id`, `privacy`, `source_ref`, `created_by`, `agent_id`); internal wiki-links for known targets.
- All **new binary, dataset, document export or non-code media**: `<artifact filename>.meta.md` with SHA256, origin, generator, owner, copyright/license, visibility, integrity status.
- All **new code and config**: folder README + traceable git history/commit, project/issue identifier in receipt. Separate sidecar only when provenance cannot be recovered from git.
- `INDEX.md`, `CHANGELOG.md`, `DECISIONS.md`, `TASKS.md`, `PROVENANCE.md` are conditional but recommended for significant projects. Avoid automatic empty placeholder explosions.

## Attribution / creator detection

Capture the original creator only when authorized provider metadata, local owner/SID, Git author+commit, signed build manifest, task execution logs, or document revision history provides evidence. A writing style, project branding, or GPT/Gemini/Claude file name is at most a `generator_hint`, **not** `created_by` evidence. If unknown: `created_by: unknown`, `attribution_confidence: unknown`; separate actor, agent, service-account and AI model. Do not expose real names in public metadata without reason.

## Reconciliation (no destructive auto-cleanup)

1. Read-only inventory: collect path, MIME/extension, timestamps, stable Drive ID/local inode, size, SHA256 (only when readable), Git commit, permissions/owner where provided, suspected category and evidence.
2. Identify collisions: duplicate names, mismatched file extensions, root-level orphans, split archives, copied release artifacts, unlabeled originals, two naming schemes within same sibling group.
3. Classify proposed destination with confidence and existing-project check. Uncertain -> `90_Review_Queue` *proposal record*, not physical move.
4. Produce review CSV/JSON with `source_id`, `proposed_parent_id`, `reason`, `risk`, `would_change_links`, `approved=false`.
5. Only after explicit approval: copy/move in small batches, verify ID/hash and Drive links/references; retain originals until signoff. Never delete without a separate explicit irreversible-delete approval.
6. Record `CHANGELOG.md`, `MIGRATIONS.md`, sync receipt, owner decision, rollback paths.

## Access control

Write gateway must reject unclassified projects, protected roots, destructive operations, secrets in public context, broad export moves, and unknown target folder IDs. Drive's actual API scopes and user privileges remain authoritative. Implement both path guard and API permission checks. Keep OAuth tokens out of repo and Drive manifest.
