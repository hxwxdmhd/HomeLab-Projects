"""Authenticated, local-only MCP transport for HKM host-side adapters.
Uses the official MCP SDK. Tokens remain in local .env and are never printed.
"""
from __future__ import annotations
import asyncio
from pathlib import Path
import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

BASE = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:8643/mcp"

def token(role="operator"):
    key = "HKM_" + role.upper() + "_TOKEN="
    for line in (BASE / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith(key):
            value = line[len(key):].strip()
            if len(value) < 32:
                raise RuntimeError("Invalid role token")
            return value
    raise RuntimeError("Missing role token")

async def call_tool(role: str, name: str, args: dict):
    headers = {"Authorization":"Bearer "+token(role)}
    async with httpx2.AsyncClient(headers=headers, trust_env=False) as http:
        async with streamable_http_client(URL, http_client=http) as (rx, tx):
            async with ClientSession(rx, tx) as session:
                await session.initialize()
                reply = await session.call_tool(name, args)
                if reply.is_error:
                    raise RuntimeError(f"MCP role={role} operation={name} failed")
                if reply.structured_content is not None:
                    return reply.structured_content
                import json
                return json.loads(reply.content[0].text)

def invoke(role: str, name: str, args: dict):
    return asyncio.run(call_tool(role, name, args))


def list_all(role: str, *, filters: dict | None = None, cap: int = 10000):
    """Fetch every visible task. Fail closed on unbounded/pagination errors."""
    page_size = 500
    results = []
    base = dict(filters or {})
    if "limit" in base or "offset" in base or not 1 <= cap <= 100000:
        raise ValueError("Invalid pagination options")
    while len(results) < cap:
        payload = invoke(role, "task_list", {**base, "limit": page_size, "offset": len(results)})
        page = payload.get("result", payload) if isinstance(payload, dict) else payload
        if not isinstance(page, list):
            raise RuntimeError("Unexpected MCP task_list response")
        results.extend(page)
        if len(page) < page_size:
            return results
    raise RuntimeError("Safety cap reached; source contains too many tasks")

if __name__ == "__main__":
    import json
    from mcp.client.streamable_http import streamable_http_client
    r=invoke("cloud_worker", "task_list", {"limit": 200})
    text=json.dumps(r,ensure_ascii=False)
    assert "HKM-Agentenfirma /" not in text
    print("SDK_MCP_CLOUD_FILTER=PASS")
