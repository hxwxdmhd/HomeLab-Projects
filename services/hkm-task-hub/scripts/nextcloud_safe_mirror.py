"""One-way, data-minimized Nextcloud desktop folder mirror.
This is NOT a native CalDAV Tasks/Deck API sync; no server-upload claim.
Only explicitly CLOUD_SAFE tasks leave the local Task Hub into a sync folder.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
from datetime import datetime,timezone
from mcp_transport import list_all

DEFAULT_DEST=Path(r"C:\Users\wsAdmin\Nextcloud2\HKM_Unified_Sync\HKM-Task-Hub-Readonly")
FIELDS=("hub_id","source_system","source_ref","project","title","status","attention","priority","updated_at")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--dest",type=Path,default=DEFAULT_DEST)
    p.add_argument("--dry-run",action="store_true")
    a=p.parse_args()
    if not a.dest.parent.is_dir():
        raise RuntimeError("Nextcloud desktop sync parent path missing; refusing fallback")
    rows=list_all("operator")
    rows=[t for t in rows if t["sensitivity"]=="CLOUD_SAFE"]
    rows.sort(key=lambda t:t["id"])
    payload=[{
        "hub_id":t["id"], "source_system":t.get("source_system",""),
        "source_ref":t.get("source_ref") or "", "project":t["project"],
        "title":t["title"], "status":t["status"],
        "attention":t["attention"], "priority":t["priority"],
        "updated_at":t["updated_at"]
    } for t in rows]
    stream=io.StringIO(newline="")
    writer=csv.DictWriter(stream,fieldnames=FIELDS,delimiter=";",lineterminator="\n")
    writer.writeheader()
    writer.writerows(payload)
    raw=("\ufeff"+stream.getvalue()).encode("utf-8")
    digest=hashlib.sha256(raw).hexdigest()
    report={"mode":"READ_ONLY_CLOUD_SAFE_MIRROR",
            "exported":len(rows),"excluded_private":True,
            "sha256":digest,
            "native_tasks_created":False,
            "remote_upload_verified":False,
            "source":"HKM Task Hub",
            "generated_at":datetime.now(timezone.utc).isoformat()}
    if not a.dry_run:
        a.dest.mkdir(parents=True,exist_ok=True)
        filename=a.dest/"HKM_TaskHub_CLOUD_SAFE.csv"
        if not filename.exists() or hashlib.sha256(filename.read_bytes()).hexdigest()!=digest:
            tmp=filename.with_suffix(".tmp")
            tmp.write_bytes(raw)
            os.replace(tmp,filename)
        manifest=a.dest/"HKM_TaskHub_CLOUD_SAFE.manifest.json"
        manifest.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=True))
if __name__=="__main__":
    main()
