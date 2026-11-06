"""Production ASGI entrypoint: uvicorn hkm_task_hub.main:app."""
from .mcp_server import create_app
app = create_app()
