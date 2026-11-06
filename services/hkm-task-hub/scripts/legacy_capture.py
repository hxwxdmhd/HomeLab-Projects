"""Capture legacy HKM-Agentenfirma tasks into the single Task Hub inbox.
Never promote a legacy status to 'done'. No network, model or remote writes.
"""
from __future__ import annotations
import argparse
import csv
import json
import re
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[4]
OLD = ROOT / "HKM-Agentenfirma" / "agent_company.sqlite"
CSV = Path(r"C:\Users\wsAdmin\Nextcloud2\HKM_Unified_Sync\2026-11-04\50_Tasks\HKM_2026-11-04_Review_v2\HKM_Aufgaben_53_v2.csv")
VALID_ID = re.compile(r"^[A-Za-z0-9_-]{3,40}$")

def connect_ro(path: Path):
    if not path.is_file():
        raise FileNotFoundError(f"Legacy task DB not found: {path}")
    con = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=6)
    con.row_factory = sqlite3.Row
    return con

def clean(value, maxlen=2000):
    return str(value or "").strip()[:maxlen]

def score(priority):
    return {"P0":5, "P1":4, "P2":3, "P3":2, "P4":1}.get(str(priority or "").upper(), 2)

def convert(row: dict):
    tid = clean(row.get("id"), 40)
    if not VALID_ID.fullmatch(tid):
        raise ValueError("Invalid task ID")
    title = clean(row.get("title"), 300)
    if not title:
        raise ValueError("Empty title")
    area = clean(row.get("area"), 100) or "Steuerung"
    status = clean(row.get("status"), 50) or "UNKNOWN"
    dep = clean(row.get("deps"), 450)
    due = clean(row.get("due"), 30)
    sys = clean(row.get("system"), 160)
    risk = clean(row.get("risk"), 50)
    agent = clean(row.get("agent"), 60)
    return {
        "project": "HKM-Agentenfirma / " + area[:90],
        "title": title,
        "description": (
            f"Legacy-Quellsystem: HKM-Agentenfirma; Quell-ID: {tid}; "
            f"Legacy-Status (kein Task-Hub-Verifier-Beleg): {status}; "
            f"Agent: {agent}; Quelle/Ziel: {sys}; Risiko: {risk}; "
            f"Fällig: {due}; Abhängigkeiten: {dep}. "
            "Vorliegende QA ist KEINE unabhängige Abschlussprüfung."
        )[:2000],
        "acceptance_criteria": clean(row.get("acceptance"), 12000) or
          "Ergebnis mit prüfbarer Evidenz, fachlichen Grenzen und offener Freigabe dokumentieren.",
        "sensitivity": "LOCAL_ONLY",
        "source_system": "hkm_agentenfirma",
        "source_ref": tid,
        "priority": score(row.get("priority")),
    }

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--source", type=Path, default=OLD)
    p.add_argument("--csv", type=Path, default=CSV)
    args = p.parse_args()
    with connect_ro(args.source) as con:
        data = [dict(x) for x in con.execute(
            "SELECT id,area,title,priority,due,deps,system,acceptance,agent,status,risk FROM tasks ORDER BY id")]
    source_ids = {x["id"] for x in data}
    csv_rows = []
    if args.csv.is_file():
        with args.csv.open(encoding="utf-8-sig", newline="") as f:
            csv_rows = list(csv.DictReader(f, delimiter=";"))
    csv_ids = {x.get("id") for x in csv_rows if x.get("id")}
    # Missing legacy IDs are captured once, never silently discarded.
    for row in csv_rows:
        if row.get("id") not in source_ids:
            data.append(dict(row))
    entries = [convert(row) for row in data]
    ids = [e["source_ref"] for e in entries]
    if len(ids) != len(set(ids)):
        raise ValueError("Conflicting duplicate source IDs, stop before import.")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries), encoding="utf-8")
    print(json.dumps({"legacy_rows":len(source_ids),"csv_rows":len(csv_rows),
        "csv_not_in_legacy":len(csv_ids-source_ids),"legacy_not_in_csv":len(source_ids-csv_ids),
        "capture_rows":len(entries),"sensitivity":"LOCAL_ONLY",
        "legacy_status_not_promoted":True},ensure_ascii=True))

if __name__ == "__main__":
    main()
