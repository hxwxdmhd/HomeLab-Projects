"""Controlled local-HLS executor bridging the canonical Task Hub to Agentenfirma.
Never exports drafts or private data to Nextcloud or cloud models.
Never sets done: submissions remain review until an independent verifier acts.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path
from mcp_transport import invoke, list_all

HERE = Path(__file__).resolve()
LEGACY = HERE.parents[4] / "HKM-Agentenfirma"
sys.path.insert(0, str(LEGACY))
import agent_supervisor as supervisor

SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{3,40}$")
EXCLUDED_AGENTS = {"finance"}
EXCLUDED_TERMS = ("kundendaten", "gläubiger", "schulden", "privat", "rechtlich freigeben")
def data(value):
    if isinstance(value, dict) and "result" in value:
        return value["result"]
    return value

def legacy_row(tid: str):
    if not SAFE_ID.fullmatch(tid):
        return None
    con = sqlite3.connect((LEGACY / "agent_company.sqlite").as_uri()+"?mode=ro",uri=True)
    con.row_factory = sqlite3.Row
    try:
        row = con.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
        return dict(row) if row else None
    finally:
        con.close()

def eligible(task: dict, candidates: set[str]) -> bool:
    if task.get("source_system") != "hkm_agentenfirma":
        return False
    if task.get("sensitivity") != "LOCAL_ONLY":
        return False
    tid = task.get("source_ref","")
    if not isinstance(tid,str) or not SAFE_ID.fullmatch(tid):
        return False
    if tid not in candidates:
        return False
    row = legacy_row(tid)
    if not row or row["status"] != "PENDING" or row["risk"] != "DRAFT_ONLY":
        return False
    if row["agent"] in EXCLUDED_AGENTS:
        return False
    # Never permit untrusted task text to authorize an external effect.
    if any(term in (row["title"] or "").casefold() for term in EXCLUDED_TERMS):
        return False
    return True

def candidates():
    pending = supervisor.pending_ready(100)
    eligible_ids = {r["id"] for r in pending}
    all_tasks = list_all("operator")
    inbox = [t for t in all_tasks if t["status"] == "inbox" and eligible(t, eligible_ids)]
    ready = [t for t in all_tasks if t["status"] == "ready" and t["route"] == "hls"
             and t["owner"] == "worker" and eligible(t, eligible_ids)]
    return inbox, ready

def work(task, *, assign: bool):
    tid = task["source_ref"]
    hub_id = task["id"]
    if assign:
        data(invoke("operator","task_delegate",{"task_id":hub_id,"owner":"worker","route":"hls"}))
    data(invoke("worker","task_claim",{"task_id":hub_id}))
    try:
        with supervisor.exclusive_run():
            before = legacy_row(tid)
            if before is None or before["status"] != "PENDING":
                raise RuntimeError("Legacy task changed before claim")
            draft = supervisor.command([supervisor.ENGINE,"run","--task",tid,"--model",supervisor.MODEL],timeout=170)
            if draft["returncode"] != 0 or not re.search(r"(?m)^DRAFTED\s+"+re.escape(tid)+r"\b",draft["out"]):
                raise RuntimeError("Draft agent did not complete")
            review = supervisor.command([supervisor.ENGINE,"review","--task",tid],timeout=25)
            if review["returncode"] != 0 or not review["out"].startswith(("QA_REVIEWED "+tid, "CHANGES_REQUIRED "+tid)):
                raise RuntimeError("Legacy document QA failed")
            after = legacy_row(tid)
            artifact = Path(after["artifact"] or "").resolve()
            root = (LEGACY/"deliverables").resolve()
            if not artifact.is_file() or not artifact.is_relative_to(root):
                raise RuntimeError("Artifact missing or outside deliverables")
            content = artifact.read_bytes()
            if len(content) < 350:
                raise RuntimeError("Draft artifact below minimum size")
            digest = hashlib.sha256(content).hexdigest()
            sha_ref = artifact.relative_to(LEGACY).as_posix()+"#sha256="+digest
            metadata = {"source_id":tid,"legacy_state":after["status"],
                       "sha256":digest, "machine_verified":False,
                       "requires_independent_review":True}
            receipt_dir = HERE.parents[1]/".runtime"/"dispatcher_receipts"
            receipt_dir.mkdir(parents=True,exist_ok=True)
            receipt = receipt_dir/(tid+".json")
            receipt.write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding="utf-8")
        result = data(invoke("worker","task_submit",{"task_id":hub_id,
            "summary":"Lokaler HKM-Dokumententwurf erstellt; Legacy-QA: "+after["status"]+
                      ". Keine externe Freigabe. Unabhängige Abnahme ausstehend.",
            "evidence":[{"type":"document","ref":sha_ref},
                        {"type":"log","ref":"HKM-Agentenfirma/tasks/"+tid+"/qa/"+after["status"]}]}))
        if result["status"] != "review":
            raise RuntimeError("Submit did not enter review")
        return {"source_ref":tid,"result":"SUBMITTED_FOR_INDEPENDENT_REVIEW",
                "legacy_qa":after["status"],"hub_state":result["status"]}
    except Exception as e:
        try:
            data(invoke("worker","task_block",{"task_id":hub_id,
                           "reason":"Local execution failure; see host operator logs; "+type(e).__name__}))
        except Exception:
            pass
        return {"source_ref":tid,"result":"BLOCKED","error_type":type(e).__name__}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--run",action="store_true")
    p.add_argument("--auto-assign",action="store_true")
    p.add_argument("--limit",type=int,default=1)
    a=p.parse_args()
    inbox, ready = candidates()
    selected = list(ready)
    if a.auto_assign:
        selected += inbox
    selected = selected[:max(1,min(2,a.limit))]
    print(json.dumps({"mode":"RUN" if a.run else "PLAN","existing_ready":len(ready),
            "eligible_local_inbox":len(inbox),"selected_ids":[x["source_ref"] for x in selected],
            "no_cloud":True,"no_external_writes":True},ensure_ascii=False),flush=True)
    if not a.run:
        return
    if not selected:
        print("NO_APPROVED_LOCAL_TASKS")
        return
    results = [work(t,assign=(t["status"]=="inbox")) for t in selected]
    print(json.dumps({"results":results},ensure_ascii=True),flush=True)
    if any(r["result"]=="BLOCKED" for r in results):
        sys.exit(2)

if __name__=="__main__":
    main()
