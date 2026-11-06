"""HKM local-only Foundry executor. Azure model access is NOT a Foundry Agent Service MCP connection.

No task data leaves host unless explicitly CLOUD_SAFE AND assigned to cloud_worker/foundry.
Use --smoke for a synthetic no-customer-data model call. --run-one requires HKM_FOUNDRY_ENABLE_EXECUTION=1.
Never sets 'done', publishes externally or writes credentials to disk.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import urllib.request
import urllib.error

from mcp_transport import invoke

ROOT = Path(__file__).resolve().parents[1]
ENDPOINT = "https://tech-hls-swedencentral.openai.azure.com/openai/v1/responses"
MODEL = "gpt-6-sol"
FORBIDDEN = re.compile(r"(?i)(password|passwd|secret|token|api[ _-]?key|schufa|gl[aä]ubiger|privat[ _-]?finanz|unterhalt|inkasso|\bsk-[a-z0-9_-]{12,}|\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b)")

def azure_token():
    p = subprocess.run(
        ["cmd.exe", "/d", "/c", "az", "account", "get-access-token",
         "--resource", "https://cognitiveservices.azure.com/", "--output", "json"],
        capture_output=True, text=True, timeout=35
    )
    if p.returncode != 0:
        raise RuntimeError("Azure CLI credential not available; no secret output")
    token = json.loads(p.stdout).get("accessToken", "")
    if len(token) < 50:
        raise RuntimeError("Azure returned no suitable access token")
    return token

def response(input_text):
    if len(input_text) > 6000:
        raise ValueError("Prompt exceeds safe limit")
    body = json.dumps({
        "model": MODEL, "input": input_text, "max_output_tokens": 350,
        "store": False, "tools": []
    }, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        ENDPOINT, data=body, method="POST",
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + azure_token()}
    )
    try:
        with urllib.request.urlopen(request, timeout=55) as res:
            obj = json.load(res)
            if res.status != 200:
                raise RuntimeError("Unexpected Azure status")
            return obj
    except urllib.error.HTTPError as exc:
        # Print provider error CODE only; never expose request, token or response body.
        try:
            body_error = json.loads(exc.read(4096))
            provider = body_error.get("error") or {}
            code = str(provider.get("code") or body_error.get("code") or "unknown")[:80]
        except (ValueError, AttributeError, TypeError):
            code = "unknown"
        raise RuntimeError("Foundry HTTP status " + str(exc.code) + " code=" + code) from None

def output_text(res):
    if isinstance(res.get("output_text"), str):
        return res["output_text"]
    parts = []
    for message in res.get("output", []):
        for item in message.get("content", []):
            if item.get("type") == "output_text":
                parts.append(str(item.get("text", "")))
    return "\n".join(parts).strip()

def unwrap(v):
    return v.get("result", v) if isinstance(v, dict) else v

def smoke():
    r = response("Synthetic connectivity test. Return only the exact word HKM_OK.")
    print(json.dumps({"foundry_inference_http": "PASS", "model": r.get("model", MODEL),
        "request_id_present": bool(r.get("id")), "text_generated": bool(output_text(r)),
        "input_tokens": r.get("usage", {}).get("input_tokens"),
        "output_tokens": r.get("usage", {}).get("output_tokens"), "task_data_sent": False}))

def planned():
    rows = unwrap(invoke("cloud_worker", "task_list", {"status": "ready", "limit": 500}))
    eligible = [x for x in rows if x.get("sensitivity") == "CLOUD_SAFE"
                and x.get("route") == "foundry" and x.get("owner") == "cloud_worker"
                and x.get("acceptance_criteria")]
    return eligible

def run_one():
    if os.environ.get("HKM_FOUNDRY_ENABLE_EXECUTION") != "1":
        raise RuntimeError("Execution explicitly disabled. Set HKM_FOUNDRY_ENABLE_EXECUTION=1")
    tasks = planned()
    if not tasks:
        print(json.dumps({"foundry_executor": "NO_ELIGIBLE_TASKS", "cloud_visibility_only": True}))
        return
    item = tasks[0]
    description = "\n".join(str(item.get(k) or "") for k in
                            ("title", "description", "acceptance_criteria"))
    if FORBIDDEN.search(description):
        raise RuntimeError("Possible sensitive content: manual classification review required")
    # Re-fetch immediately and reject any changed assignment before model call.
    current = unwrap(invoke("cloud_worker", "task_get", {"task_id": item["id"]}))
    if any(current.get(k) != item.get(k) for k in
           ("version", "sensitivity", "route", "owner", "status")):
        raise RuntimeError("Task changed since eligibility check")
    invoke("cloud_worker", "task_claim", {"task_id": item["id"]})
    try:
        prompt = ("Prepare a DRAFT ONLY. Do not claim completion or perform external actions. "
                  "Identify missing evidence and risks. Task:\n" + description)
        reply = response(prompt)
        draft = output_text(reply)
        if not draft:
            raise RuntimeError("Foundry returned no draft content")
        output_dir = ROOT / ".runtime" / "foundry_drafts"
        output_dir.mkdir(parents=True, exist_ok=True)
        ident = str(item["id"])
        if not re.fullmatch(r"[a-f0-9-]{36}", ident):
            raise RuntimeError("Invalid task UUID")
        f = output_dir / (ident + ".md")
        if f.exists():
            raise RuntimeError("Existing draft: cannot overwrite")
        f.write_text("DRAFT — NOT APPROVED\n\n" + draft, encoding="utf-8")
        digest = hashlib.sha256(f.read_bytes()).hexdigest()
        invoke("cloud_worker", "task_submit", {"task_id": ident,
            "summary": "Azure Foundry produced a draft, independent review pending",
            "evidence": [{"type": "document", "ref": "foundry_drafts/" + ident + ".md#sha256=" + digest}]})
        print(json.dumps({"foundry_executor": "SUBMITTED_FOR_REVIEW", "task_id": ident,
                          "model": MODEL, "done": False}))
    except Exception:
        try:
            invoke("cloud_worker", "task_block", {"task_id": item["id"],
                   "reason": "Foundry execution failed, manual operator review required"})
        except Exception:
            pass
        raise

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--run-one", action="store_true")
    args = parser.parse_args()
    if args.smoke:
        smoke()
    elif args.run_one:
        run_one()
    else:
        choices = planned()
        print(json.dumps({"mode": "PLAN", "eligible": len(choices),
                          "ids": [x["id"] for x in choices[:10]],
                          "cloud_safe_required": True, "execution_enabled": False}))
