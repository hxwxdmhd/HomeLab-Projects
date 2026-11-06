"""Review-first import of a local JSONL backlog, dry-run unless --apply is provided.

No connector calls, no credential processing, no automatic cloud classification.
"""
import argparse
import json
import os
from pathlib import Path
from hkm_task_hub.store import TaskStore
from hkm_task_hub.auth import Principal

parser = argparse.ArgumentParser()
parser.add_argument("path", type=Path)
parser.add_argument("--apply", action="store_true", help="Mutate the configured DB")
args = parser.parse_args()
if not args.path.is_file():
    raise SystemExit("Input JSONL file not found")
entries = []
for i, line in enumerate(args.path.read_text(encoding="utf-8").splitlines(), 1):
    if not line.strip():
        continue
    try:
        obj = json.loads(line)
        if not isinstance(obj, dict) or not obj.get("title"):
            raise ValueError("Each line needs a title")
        unknown = set(obj) - {"title", "project", "description", "acceptance_criteria",
                              "sensitivity", "source_system", "source_ref", "priority"}
        if unknown:
            raise ValueError("Unsupported fields: " + str(unknown))
        # Importing new tasks never accepts status='done', evidence or claimed owner.
        entries.append(obj)
    except (json.JSONDecodeError, ValueError) as e:
        raise SystemExit(f"Line {i}: {e}") from e
print(f"Valid JSONL rows: {len(entries)}. Mode: {'WRITE' if args.apply else 'DRY-RUN'}")
if not args.apply:
    for entry in entries:
        print(f"  {entry.get('project', 'inbox')}: {entry['title']}")
else:
    db = TaskStore(os.environ["HKM_DATABASE_URL"])
    p = Principal("operator", "operator")  # local filesystem execution is the authorization boundary
    counts = {"created": 0, "duplicate": 0}
    for entry in entries:
        result = db.capture(p, **entry)
        counts["duplicate" if result["duplicate"] else "created"] += 1
    print(f"Import complete: {counts}")
