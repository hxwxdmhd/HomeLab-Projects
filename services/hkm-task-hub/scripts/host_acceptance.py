"""On-host acceptance probe. Read secrets only from the running container env."""
from __future__ import annotations
import asyncio
import json
import os
import sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from hkm_task_hub.auth import Principal
from hkm_task_hub.store import TaskStore

def seed() -> None:
    db = TaskStore(os.environ["HKM_DATABASE_URL"])
    path = "/tmp/hkm_seed.jsonl"
    rows = [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]
    counts = {"created": 0, "duplicate": 0}
    for row in rows:
        result = db.capture(Principal("operator", "host_seed"), **row)
        counts["duplicate" if result["duplicate"] else "created"] += 1
    print("SEED", counts, flush=True)
    assert len(db.list(Principal("operator", "test"), limit=100)) >= 10
    assert len(db.list(Principal("cloud_reader", "test"), limit=100)) == 0
    print("DB_PRIVACY_FILTER=PASS", flush=True)

async def probe(role: str) -> None:
    from mcp.client.streamable_http import streamable_http_client
    from mcp import ClientSession
    import httpx2
    headers = {"Authorization": "Bearer " + os.environ["HKM_" + role.upper() + "_TOKEN"]}
    async with httpx2.AsyncClient(headers=headers) as client, streamable_http_client("http://127.0.0.1:8643/mcp", http_client=client) as (rx, tx):
        async with ClientSession(rx, tx) as sess:
            await sess.initialize()
            tools = await sess.list_tools()
            names = [t.name for t in tools.tools]
            assert len(names) == 14, names
            assert "task_verify" in names and "task_list" in names
            health = await sess.call_tool("task_health", {})
            assert not health.is_error, "health tool returned error"
            result = await sess.call_tool("task_list", {"limit": 100})
            assert not result.is_error, "task_list error"
            if role in {"cloud_reader", "cloud_worker"}:
                payload = result.model_dump_json()
                assert "hkm-taskhub-prereq-001" not in payload
                assert "HKM-Infrastruktur" not in payload
                print("CLOUD_FILTER=PASS", flush=True)
            if role == "worker":
                denied = await sess.call_tool("task_verify", {
                    "task_id": "nonexistent",
                    "passed": True,
                    "check_type": "test",
                    "check_ref": "no-proof",
                    "rationale": "denial check"
                })
                assert denied.is_error, "worker must not verify"
                print("WORKER_VERIFY_DENIAL=PASS", flush=True)
            print("MCP_" + role.upper() + "=PASS tools=" + str(len(names)), flush=True)

def board() -> None:
    with urlopen("http://127.0.0.1:8645/healthz", timeout=5) as r:
        assert r.status == 200
    try:
        urlopen("http://127.0.0.1:8645/api/tasks", timeout=5)
        raise AssertionError("missing authorization not rejected")
    except HTTPError as e:
        assert e.code == 401
    req = Request("http://127.0.0.1:8645/api/tasks",
                  headers={"Authorization": "Bearer " + os.environ["HKM_OPERATOR_TOKEN"]})
    with urlopen(req, timeout=5) as r:
        obj = json.load(r)
        assert len(obj["tasks"]) >= 10
        print("BOARD_AUTH=PASS tasks=" + str(len(obj["tasks"])), flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "seed":
        seed()
    elif sys.argv[1] == "mcp":
        asyncio.run(probe("operator"))
        asyncio.run(probe("cloud_reader"))
        asyncio.run(probe("cloud_worker"))
        asyncio.run(probe("worker"))
    elif sys.argv[1] == "board":
        board()
    else:
        raise SystemExit("Usage: host_acceptance.py seed|mcp|board")
