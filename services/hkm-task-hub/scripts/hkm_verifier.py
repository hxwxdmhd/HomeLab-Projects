"""Independent file evidence verifier for HKM local drafts.
Does not accept a worker's self-report as final proof. On successful checks,
keeps business deliverables in review for HUMAN acceptance. An objective failure
can be moved to changes_needed by verifier role when --apply-fail is supplied.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from mcp_transport import invoke, list_all

HERE = Path(__file__).resolve()
ROOT = HERE.parents[4] / "HKM-Agentenfirma"
DRAFTS = (ROOT / "deliverables").resolve()
VALID_PATH = re.compile(r"^(deliverables/[A-Za-z0-9_.-]+\.md)#sha256=([0-9a-f]{64})$")
REPORTS = HERE.parents[1] / ".runtime" / "verifier_reports"

def unwrap(v):
    return v.get("result",v) if isinstance(v,dict) else v

def inspect(task):
    problems=[]
    if task.get("sensitivity") != "LOCAL_ONLY":
        problems.append("wrong sensitivity")
    if task.get("status") != "review" or task.get("route") != "hls":
        problems.append("not an HLS submitted review")
    ref=task.get("source_ref") or ""
    if not re.fullmatch(r"[A-Za-z0-9_-]{3,40}",ref):
        problems.append("unsafe source reference")
    evidence=task.get("evidence") or []
    docs=[x["ref"] for x in evidence if x.get("type")=="document" and isinstance(x.get("ref"),str)]
    if len(docs)!=1:
        problems.append("expected exactly one document proof")
        return problems, {}
    match=VALID_PATH.fullmatch(docs[0])
    if not match:
        problems.append("invalid evidence ref or missing sha256")
        return problems, {}
    path=(ROOT / match.group(1)).resolve()
    if not path.is_relative_to(DRAFTS) or not path.is_file():
        problems.append("artifact missing/outside trusted directory")
        return problems, {}
    raw=path.read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    if digest!=match.group(2):
        problems.append("artifact checksum mismatch")
    if len(raw)<350:
        problems.append("artifact too short")
    content=raw.decode("utf-8",errors="replace")
    if "NICHT FREIGEGEBEN" not in content:
        problems.append("draft approval warning missing")
    if "UNGEPRÜFT" not in content:
        problems.append("unapproved prices warning missing")
    if "Offene" not in content and "prüfen" not in content.casefold():
        problems.append("open review items missing")
    con=sqlite3.connect((ROOT/"agent_company.sqlite").as_uri()+"?mode=ro",uri=True)
    try:
        row=con.execute("SELECT status,artifact,risk FROM tasks WHERE id=?",(ref,)).fetchone()
        qa=con.execute("SELECT verdict,artifact FROM reviews WHERE task_id=? ORDER BY review_id DESC LIMIT 1",(ref,)).fetchone()
        if not row or row[0]!="QA_REVIEWED" or row[2]!="DRAFT_ONLY":
            problems.append("legacy source not in reviewed draft-only state")
        if not qa or qa[0]!="QA_REVIEWED" or Path(qa[1]).resolve()!=path:
            problems.append("independent QA receipt missing or mismatched")
    finally:
        con.close()
    return problems, {"sha256":digest,"source_ref":ref,"path":match.group(1),"size":len(raw)}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--apply-fail",action="store_true")
    args=ap.parse_args()
    items=list_all("verifier", filters={"status": "review"})
    pending=[t for t in items if t.get("source_system")=="hkm_agentenfirma" and t.get("route")=="hls"]
    results=[]
    REPORTS.mkdir(parents=True,exist_ok=True)
    for task in pending:
        problems,proof=inspect(task)
        outcome="HUMAN_REVIEW_REQUIRED" if not problems else "INDEPENDENT_CHECK_FAILED"
        record={"hub_id":task["id"],"source_ref":task.get("source_ref"),
                "check":"document_hash+file+legacy_sqlite_review",
                "outcome":outcome,"problems":problems,"proof":proof,
                "verified_at":datetime.now(timezone.utc).isoformat(),
                "final_business_approval":False}
        (REPORTS/(task["id"]+".json")).write_text(json.dumps(record,indent=2,ensure_ascii=True),encoding="utf-8")
        if problems and args.apply_fail:
            unwrap(invoke("verifier","task_verify",{
                "task_id":task["id"],"passed":False,"check_type":"test",
                "check_ref":"local-verifier-receipt:"+task["id"],
                "rationale":"Independent artifact/QA verification failed: "+", ".join(problems)[:1600]}))
            outcome="CHANGES_NEEDED"
        results.append({"source_ref":task.get("source_ref"),"outcome":outcome,
                        "checks_passed":not bool(problems)})
    print(json.dumps({"review_count":len(pending),"results":results,
                      "no_auto_business_approval":True},ensure_ascii=True))

if __name__ == "__main__":
    main()
