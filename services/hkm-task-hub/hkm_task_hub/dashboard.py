"""Read-only localhost taskboard, with volatile in-tab Bearer token (never stored)."""
import os
from pathlib import Path
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Route
from .auth import principal_from_token
from .store import TaskStore


def make_app(store: TaskStore | None = None):
    store = store or TaskStore(os.environ["HKM_DATABASE_URL"])

    async def homepage(request: Request):
        path = Path(__file__).with_name("board.html")
        return HTMLResponse(path.read_text(encoding="utf-8"), headers={"Cache-Control": "no-store"})

    async def tasks(request: Request):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return JSONResponse({"error": "Bearer token required"}, status_code=401,
                                headers={"Cache-Control": "no-store"})
        principal = principal_from_token(header[7:])
        if not principal:
            return JSONResponse({"error": "Invalid token"}, status_code=401,
                                headers={"Cache-Control": "no-store"})
        try:
            values = []
            while len(values) < 10000:
                page = store.list(principal, limit=500, offset=len(values))
                values.extend(page)
                if len(page) < 500:
                    break
            if len(values) == 10000:
                raise RuntimeError("Taskboard safety cap exceeded; use filtered MCP task_list")
        except Exception:
            return JSONResponse({"error": "Task retrieval failed"}, status_code=503)
        return JSONResponse({"tasks": values}, headers={"Cache-Control": "no-store"})

    async def health(request: Request):
        try:
            store.health()
            return JSONResponse({"status": "ok"})
        except Exception:
            return JSONResponse({"status": "unavailable"}, status_code=503)

    return Starlette(routes=[Route("/", homepage), Route("/api/tasks", tasks),
                             Route("/healthz", health)])


app = make_app() if os.environ.get("HKM_DATABASE_URL") else None
