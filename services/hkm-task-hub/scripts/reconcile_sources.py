"""Review-first, idempotent import: legacy SQLite and Google Sheets snapshots -> Task Hub.
No external writes, no automatic done, no promotion of sensitive records to CLOUD_SAFE.
Run INSIDE the Task Hub MCP container with HKM_DATABASE_URL set.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from hkm_task_hub.auth import Principal
from hkm_task_hub.store import TaskStore

PRIORITY = {"sheet_operator_workbook": 3, "sheet_agent_board": 2, "legacy_agent_company": 1}
SOURCE_LIMIT = 1200

def read_sources(paths):
    rows = defaultdict(list)
    hashes = {}
    for path in paths:
        p = Path(path)
        if not p.is_file():
            raise SystemExit("Missing source snapshot: " + p.name)
        raw = p.read_bytes()
        hashes[p.name] = hashlib.sha256(raw).hexdigest()
        for linenum, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except ValueError as exc:
                raise SystemExit(f"Invalid {p.name} at line {linenum}: {exc}") from None
            if not isinstance(rec, dict):
                raise SystemExit(f"Non-dictionary source record {p.name}:{linenum}")
            system = str(rec.get("source_system") or "").strip()
            ref = str(rec.get("source_ref") or "").strip()
            key = ref.rsplit(":", 1)[-1] if system.startswith("sheet_") else ref
            if system not in PRIORITY or not re.fullmatch(r"[A-Za-z0-9_.:-]{3,150}", key):
                raise SystemExit(f"Unrecognized source identity: {p.name}:{linenum}")
            if not str(rec.get("title") or "").strip():
                raise SystemExit(f"Missing title: {p.name}:{linenum}")
            if rec.get("sensitivity") != "LOCAL_ONLY":
                raise SystemExit(f"Unsafe sensitivity in source {p.name}:{linenum}")
            rows[key].append(rec)
    return rows, hashes

def norm(text):
    return " ".join(str(text or "").casefold().split())

def desired(key, group):
    ranked = sorted(group, key=lambda x: PRIORITY[x["source_system"]], reverse=True)
    primary = ranked[0]
    sheet_titles = {norm(r["title"]) for r in ranked if r["source_system"].startswith("sheet_")}
    conflict = len(sheet_titles) > 1
    source_names = sorted({r["source_system"] for r in ranked})
    desc = str(primary.get("description") or "").strip()
    desc += "\nProvenienz: " + ", ".join(source_names)
    desc += "\nQuell-ID: " + key
    if any(norm(r["title"]) != norm(primary["title"]) for r in ranked):
        desc += "\nACHTUNG: Abweichender Alttitel, vor Freigabe Quellen vergleichen."
    return {
        "title": str(primary["title"])[:299],
        "project": str(primary.get("project") or "HKM-Review")[:120],
        "description": desc[:49000],
        "acceptance_criteria": str(primary.get("acceptance_criteria") or
                                   "Explizite Quellen-, Evidenz- und Abnahmeprüfung erforderlich.")[:19000],
        "priority": int(primary.get("priority", 2)),
        "sensitivity": "LOCAL_ONLY",
        "source_system": "hkm_reconciled",
        "source_ref": "id:" + key
    }, conflict, source_names

def main():
    p = argparse.ArgumentParser()
    p.add_argument("snapshots", nargs="+")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--report", default="/tmp/hkm-reconciliation-report.json")
    args = p.parse_args()
    if len(args.snapshots) > 10:
        raise SystemExit("Unexpected number of sources")
    grouped, hashes = read_sources(args.snapshots)
    db = TaskStore(__import__("os").environ["HKM_DATABASE_URL"])
    actor = Principal("operator", "snapshot_reconciler")
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dry_run": not args.apply,
        "source_snapshots_sha256": hashes,
        "source_records": sum(len(v) for v in grouped.values()),
        "unique_ids": len(grouped),
        "cross_source_overlap": sum(len(v)-1 for v in grouped.values()),
        "created": 0, "already_present": 0, "skipped_conflicts": [], "conflict_tasks_created": 0,
        "drift_existing": [], "sensitivity": "LOCAL_ONLY", "status_created": "inbox/unread"
    }
    for key in sorted(grouped):
        record, conflict, source_names = desired(key, grouped[key])
        if conflict:
            report["skipped_conflicts"].append({"source_id": key, "sources": source_names})
            if args.apply:
                titles = "; ".join(x["source_system"] + ": " + str(x["title"])[:250]
                                   for x in sorted(grouped[key], key=lambda r: r["source_system"]))
                review = db.capture(actor,
                    title=("Quellenkonflikt HKM: " + key)[:299],
                    project="HKM-Quellenprüfung",
                    description=("Gleiche Quell-ID, widersprüchliche Sheet-Titel. " + titles)[:49000],
                    acceptance_criteria="Original-Zeilen beider Sheets prüfen, Aufgabentitel und Status manuell harmonisieren.",
                    sensitivity="LOCAL_ONLY", source_system="hkm_sync_conflict", source_ref=key,
                    priority=5)
                if not review.get("duplicate"):
                    report["conflict_tasks_created"] += 1
                if review["attention"] != "needs_discussion":
                    db.acknowledge(actor, review["id"], "needs_discussion")
            continue
        if not args.apply:
            continue
        found = db.capture(actor, **record)
        if found.get("duplicate"):
            report["already_present"] += 1
            changed = [k for k in ("title", "project", "description", "acceptance_criteria", "priority")
                       if found.get(k) != record[k]]
            # Archived aliases deliberately carry a canonical-pointer suffix; ignore only that local metadata drift.
            if found.get("status") == "archived" and found.get("source_system") == "hkm_reconciled":
                changed = [k for k in changed if k != "description"]
            if changed:
                report["drift_existing"].append({"source_id": key, "fields": changed})
        else:
            report["created"] += 1
    if len(report["drift_existing"]) > SOURCE_LIMIT:
        raise SystemExit("Unexpectedly large sync drift")
    out = Path(args.report)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "dry_run": report["dry_run"], "source_records": report["source_records"],
        "unique_ids": report["unique_ids"], "cross_source_overlap": report["cross_source_overlap"],
        "created": report["created"], "already_present": report["already_present"],
        "conflict_tasks_created": report["conflict_tasks_created"],
        "conflicting_ids": [x["source_id"] for x in report["skipped_conflicts"]],
        "drift_review": len(report["drift_existing"]), "report": str(out),
        "all_new_tasks_inbox_unread": True, "cloud_export": False
    }, ensure_ascii=False))

if __name__ == "__main__":
    main()
