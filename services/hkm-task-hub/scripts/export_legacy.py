"""Read-only legacy agent task snapshot. Never writes to the legacy agent DB."""
from __future__ import annotations
import argparse
import json
import re
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parents[1]
DEFAULT_DB = Path(__file__).resolve().parents[4] / "HKM-Agentenfirma" / "agent_company.sqlite"
OUT = HERE / ".local" / "imports" / "legacy_agent_tasks_20261106.jsonl"

def export(db: Path, destination: Path):
    if not db.is_file():
        raise FileNotFoundError("Legacy agent database not found")
    con = sqlite3.connect("file:" + db.as_posix() + "?mode=ro", uri=True, timeout=15)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT id,title,area,priority,acceptance,status,due,agent,artifact,system,risk,owner FROM tasks ORDER BY id"
    ).fetchall()
    con.close()
    result = []
    for r in rows:
        key = str(r["id"] or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9_:.\\-]{3,120}", key):
            continue
        def value(k, limit=800):
            return str(r[k] or "").strip().replace("\n", " ").replace("\r", " ")[:limit]
        prio = re.search(r"P([0-5])", value("priority", 20), re.I)
        description = "; ".join((
            "source=legacy_agent_company", "legacy_status=" + value("status", 40),
            "area=" + value("area", 80), "agent=" + value("agent", 120),
            "risk=" + value("risk", 45), "due=" + value("due", 70),
            "system=" + value("system", 200),
            "artifact_ref=" + value("artifact", 700),
        ))
        result.append({
            "title": value("title", 299), "project": "HKM-Agentenfirma/" + value("area", 90),
            "description": description[:4000],
            "acceptance_criteria": value("acceptance", 4500) or "Sichtung und verifizierte Abnahme erforderlich.",
            "priority": max(0, 5-int(prio.group(1))) if prio else 2,
            "sensitivity": "LOCAL_ONLY",
            "source_system": "legacy_agent_company",
            "source_ref": key,
        })
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = destination.with_suffix(destination.suffix + ".tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as f:
        for row in result:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    temp.replace(destination)
    print(json.dumps({"source": "legacy_agent_company", "rows": len(rows),
                      "exported": len(result), "read_only": True,
                      "existing_status_not_trusted": True}, ensure_ascii=False))
    return len(result)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--database", type=Path, default=DEFAULT_DB)
    p.add_argument("--output", type=Path, default=OUT)
    a = p.parse_args()
    export(a.database, a.output)
