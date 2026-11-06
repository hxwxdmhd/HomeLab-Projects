"""Synthetic Foundry + HKM Task Hub E2E. No customer or private task data used.

Only closes its own fixed synthetic test task after objectively checking file SHA256.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from mcp_transport import invoke
ROOT = Path(__file__).resolve().parents[1]
SOURCE_REF="hkm-foundry-synthetic-e2e-20261106"

def unwrap(v):
    return v.get("result",v) if isinstance(v,dict) else v

def main():
    p=unwrap(invoke("operator","task_capture",{
        "title":"Foundry synthetic healthcheck example (test only)",
        "project":"HKM-Integrationtests",
        "description":"Create two hypothetical localhost HTTP health-check assertions. No customer data.",
        "acceptance_criteria":"Draft exists and has verified SHA-256; independent test verifies exact file contents.",
        "sensitivity":"CLOUD_SAFE",
        "source_system":"hkm_foundry_e2e_test",
        "source_ref":SOURCE_REF,"priority":1}))
    tid=p["id"]
    if p["status"]=="done":
        print(json.dumps({"FOUNDRY_E2E":"PASS_ALREADY_DONE","synthetic_only":True}))
        return
    if p["status"] in {"inbox","blocked","changes_needed"}:
        p=unwrap(invoke("operator","task_delegate",{
            "task_id":tid,"owner":"cloud_worker","route":"foundry"}))
    assert p["status"]=="ready",p["status"]
    env=dict(os.environ,HKM_FOUNDRY_ENABLE_EXECUTION="1")
    cp=subprocess.run([sys.executable,str(ROOT/"scripts"/"foundry_local_bridge.py"),"--run-one"],
                      cwd=ROOT,env=env,capture_output=True,text=True,timeout=100)
    if cp.returncode!=0:
        tail=(cp.stderr or "").strip().splitlines()
        print(json.dumps({"executor_exit":cp.returncode,"error_hint":tail[-1][:150] if tail else "unknown"}))
        raise RuntimeError("Foundry executor failed (task data and credentials not displayed)")
    p=unwrap(invoke("operator","task_get",{"task_id":tid}))
    assert p["status"]=="review",p["status"]
    evidence=p.get("evidence") or []
    assert len(evidence)==1 and evidence[0]["type"]=="document"
    proof=evidence[0]["ref"]
    prefix="foundry_drafts/"+tid+".md#sha256="
    assert proof.startswith(prefix)
    path=(ROOT/".runtime"/"foundry_drafts"/(tid+".md")).resolve()
    assert path.is_file()
    raw=path.read_bytes()
    assert raw.startswith(b"DRAFT") and len(raw)>50
    digest=hashlib.sha256(raw).hexdigest()
    assert digest==proof[len(prefix):]
    p=unwrap(invoke("verifier","task_verify",{
        "task_id":tid,"passed":True,"check_type":"test",
        "check_ref":"synthetic_e2e_sha256:"+digest,
        "rationale":"Independent file-existence, draft marker, length and SHA256 verification for a synthetic task only"}))
    assert p["status"]=="done",p["status"]
    print(json.dumps({"FOUNDRY_E2E":"PASS","synthetic_only":True,
                      "verified_status":p["status"],"local_draft_sha256_match":True}))

if __name__=="__main__":
    main()
