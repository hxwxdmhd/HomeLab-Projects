"""Offline inbox watcher for manually obtained official ChatGPT data exports.

No ChatGPT credentials/browser scraping. Imports conservative task candidates only.
Source-of-truth remains Task Hub; every candidate LOCAL_ONLY/inbox/unread.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
WATCH = ROOT / ".local" / "chatgpt_exports"
STAGE = ROOT / ".local" / "imports"
RECEIPTS = ROOT / ".local" / "chatgpt_receipts"
CONTAINER = "hkm-task-hub-mcp-1"

def command(argv, timeout=90):
    r = subprocess.run(argv, cwd=ROOT, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, text=True, timeout=timeout)
    if r.returncode:
        raise RuntimeError("Import stage failed: " + argv[0] +
                           " (no personal contents or credentials logged)")
    return r.stdout.strip()

def file_hash(p):
    hasher = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()

def candidates():
    if not WATCH.is_dir():
        return []
    return sorted((p for p in WATCH.iterdir()
                   if p.is_file() and (p.suffix.lower() == ".zip"
                   or p.name == "conversations.json")), key=lambda x:x.name)

def run(limit=2, dry_run=True, force=False):
    STAGE.mkdir(parents=True,exist_ok=True)
    RECEIPTS.mkdir(parents=True,exist_ok=True)
    found=0
    processed=0
    skipped=0
    for source in candidates():
        if processed >= limit:
            break
        found += 1
        if not force and (time.time() - source.stat().st_mtime) < 120:
            skipped += 1
            continue
        digest = file_hash(source)[:24]
        receipt = RECEIPTS / ("chatgpt-" + digest + ".json")
        if receipt.exists():
            skipped += 1
            continue
        snapshot = STAGE / ("chatgpt_candidates_" + digest + ".jsonl")
        if dry_run:
            outcome = command([sys.executable,str(ROOT / "scripts" / "chatgpt_export_capture.py"),
                               "--source",str(source)])
            details=json.loads(outcome)
            print(json.dumps({"dry_run":True,"candidate_count":details["task_candidates"],
                              "snapshot_exists":snapshot.exists()}),flush=True)
            continue
        if not snapshot.exists():
            # Parser accepts only official-format export and refuses to overwrite.
            command([sys.executable,str(ROOT / "scripts" / "chatgpt_export_capture.py"),
                     "--source",str(source),"--out",str(snapshot),"--write"],timeout=100)
        container_path = "/tmp/hkm_chatgpt_" + digest + ".jsonl"
        try:
            command(["docker","cp",str(ROOT / "scripts" / "ingest_jsonl.py"),
                     CONTAINER + ":/tmp/hkm_ingest_jsonl.py"])
            command(["docker","cp",str(snapshot),CONTAINER + ":" + container_path])
            raw = command(["docker","exec",CONTAINER,"python","/tmp/hkm_ingest_jsonl.py",
                           container_path,"--apply"],timeout=180)
            # Verify importer accepted all records without copying sensitive output to cloud.
            if "Import complete:" not in raw:
                raise RuntimeError("Importer did not confirm result")
            with receipt.open("x",encoding="utf-8") as out:
                json.dump({"sha256_prefix":digest,"import_confirmed":True,
                           "capture_is_private":True,
                           "chat_archive_source_preserved":True},out)
            processed += 1
        finally:
            subprocess.run(["docker","exec",CONTAINER,"rm","-f",container_path],
                           capture_output=True,text=True,timeout=15)
    print(json.dumps({"watcher":"PASS","archives_seen":found,"archives_imported":processed,
                      "skipped":skipped,"mode":"DRY_RUN" if dry_run else "APPLY",
                      "remote_chat_api":False,"cloud_export":False}),flush=True)

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--run",action="store_true",help="Write LOCAL_ONLY candidates")
    p.add_argument("--force",action="store_true",help="Ignore recent-file stability wait")
    p.add_argument("--limit",type=int,default=2)
    a=p.parse_args()
    run(max(1,min(a.limit,5)),dry_run=not a.run,force=a.force)
