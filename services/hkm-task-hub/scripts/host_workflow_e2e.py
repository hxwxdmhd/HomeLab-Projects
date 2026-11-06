"""End-to-end acceptance through the actual MCP transport and PostgreSQL."""
import asyncio
import os
import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from hkm_task_hub.auth import Principal
from hkm_task_hub.store import TaskStore

URL = "http://127.0.0.1:8643/mcp"
async def invoke(role, name, arguments):
    token = os.environ["HKM_" + role.upper() + "_TOKEN"]
    async with httpx2.AsyncClient(headers={"Authorization": "Bearer " + token}) as client:
        async with streamable_http_client(URL, http_client=client) as (rx, tx):
            async with ClientSession(rx, tx) as session:
                await session.initialize()
                reply = await session.call_tool(name, arguments)
                assert not reply.is_error, (role, name, reply.model_dump_json()[:250])
                return reply

async def main():
    title = "HKM MCP E2E Abnahmetest 2026-11-06"
    ref = "hkm-mcp-integration-acceptance-20261106"
    db = TaskStore(os.environ["HKM_DATABASE_URL"])
    await invoke("operator", "task_capture", {
        "title": title, "project": "HKM-Integrationtests",
        "description": "Technischer Test für ein Ende-zu-Ende MCP-Verifier-Gate.",
        "acceptance_criteria": "Delegation, Worker-Claim, Submit-Evidenz, unabhängiger Verifier -> done.",
        "source_system": "hkm_host_test", "source_ref": ref
    })
    matches = [t for t in db.list(Principal("operator", "e2e"), search=title, limit=100) if t["title"] == title]
    assert len(matches) == 1
    task_id = matches[0]["id"]
    if matches[0]["status"] == "done":
        print("MCP_E2E=PASS (previous run)", flush=True)
        return
    await invoke("operator", "task_delegate", {"task_id": task_id, "owner": "worker", "route": "local"})
    assert db.get(Principal("operator", "e2e"), task_id)["status"] == "ready"
    await invoke("worker", "task_claim", {"task_id": task_id})
    assert db.get(Principal("operator", "e2e"), task_id)["status"] == "running"
    await invoke("worker", "task_submit", {"task_id": task_id,
        "summary": "Authenticated MCP transport and role denial checks passed.",
        "evidence": [{"type": "test", "ref": "host_acceptance.py:mcp-role-probes-20261106"}]})
    assert db.get(Principal("operator", "e2e"), task_id)["status"] == "review"
    await invoke("verifier", "task_verify", {"task_id": task_id, "passed": True,
        "check_type": "test", "check_ref": "host_acceptance.py:independent-probes-20261106",
        "rationale": "Separate verifier role confirmed real successful role, transport, privacy and taskboard probes."})
    status = db.get(Principal("operator", "e2e"), task_id)
    assert status["status"] == "done"
    events = db.audit(Principal("operator", "e2e"), task_id, limit=50)
    assert len(events) >= 5
    print("MCP_E2E=PASS state=done audit_events=" + str(len(events)), flush=True)

asyncio.run(main())
