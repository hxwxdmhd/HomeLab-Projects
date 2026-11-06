"""Authentication smoke over tailnet HTTPS: no tokens printed."""
import asyncio
import json
import pathlib
import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

URL = "https://ho-workstation.tailcf82e4.ts.net:8446/mcp"
root = pathlib.Path(__file__).resolve().parents[1]
env = dict(line.split("=", 1) for line in (root / ".env").read_text(encoding="utf-8").splitlines() if "=" in line and not line.startswith("#"))
token = env["HKM_CLOUD_READER_TOKEN"]

async def probe():
    async with httpx2.AsyncClient(headers={"Authorization": "Bearer " + token}, timeout=20, trust_env=False) as http:
        async with streamable_http_client(URL, http_client=http) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                result = await session.call_tool("task_list", {"limit": 20})
                if result.is_error: raise RuntimeError("MCP list rejected")
                details = result.model_dump_json()
                if "HKM-Agentenfirma /" in details: raise RuntimeError("Private task disclosed")
                print(json.dumps({"TAILNET_MCP_AUTH": "PASS", "tools": len(tools.tools), "local_only_visible": False, "url": URL}))
asyncio.run(probe())
