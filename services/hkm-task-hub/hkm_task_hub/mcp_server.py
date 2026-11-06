"""MCP 2026 HTTP endpoint. Uses official MCP Python SDK v2 (MCPServer)."""
from __future__ import annotations

import os
from pydantic import AnyHttpUrl
from mcp.server.mcpserver import MCPServer
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.transport_security import TransportSecuritySettings

from .auth import Principal, PolicyError, principal_from_token, validate_tokens
from .store import TaskStore
from .router import suggest_route


class StaticRoleVerifier(TokenVerifier):
    """Preprovisioned local keys. Replace with JWT/JWKS for public production use."""
    def __init__(self, resource_url: str):
        self.resource_url = resource_url

    async def verify_token(self, token: str) -> AccessToken | None:
        p = principal_from_token(token)
        if p is None:
            return None
        return AccessToken(token=token, client_id=p.role, subject=p.actor,
                           scopes=["hkm:tasks"], resource=self.resource_url)


def current_principal() -> Principal:
    verified = get_access_token()
    if verified is None or verified.client_id is None:
        raise PolicyError("Authorization required")
    return Principal(role=verified.client_id, actor=verified.subject or verified.client_id)


def create_server() -> MCPServer:
    validate_tokens()
    database_url = os.environ["HKM_DATABASE_URL"]
    resource_url = os.getenv("HKM_PUBLIC_MCP_URL", "http://127.0.0.1:8643/mcp")
    issuer_url = os.getenv("HKM_AUTH_ISSUER_URL", "https://auth.invalid")
    store = TaskStore(database_url)
    server = MCPServer(
        "HKM Task Hub",
        instructions="A task is done ONLY after task_verify by an independent verifier."
            " Capture first, attach acceptance criteria, delegate, submit evidence, verify.",
        token_verifier=StaticRoleVerifier(resource_url),
        auth=AuthSettings(issuer_url=AnyHttpUrl(issuer_url),
                          resource_server_url=AnyHttpUrl(resource_url),
                          required_scopes=["hkm:tasks"], validate_token_resource=True),
    )

    @server.tool()
    def task_capture(title: str, project: str = "inbox", description: str = "",
                     acceptance_criteria: str = "", sensitivity: str = "LOCAL_ONLY",
                     source_system: str = "manual", source_ref: str = "", priority: int = 2) -> dict:
        """Store a new unread source item; deduplicate by source reference/fingerprint.
        Defaults to LOCAL_ONLY. Models must not assume the user has read a source item.
        """
        return store.capture(current_principal(), title=title, project=project, description=description,
                             acceptance_criteria=acceptance_criteria, sensitivity=sensitivity,
                             source_system=source_system, source_ref=source_ref, priority=priority)

    @server.tool()
    def task_create(title: str, project: str = "inbox", description: str = "",
                    acceptance_criteria: str = "", sensitivity: str = "LOCAL_ONLY",
                    source_system: str = "manual", source_ref: str = "", priority: int = 2) -> dict:
        """Create a task in the central inbox. Done is never set by task creation."""
        return store.capture(current_principal(), title=title, project=project,
                             description=description, acceptance_criteria=acceptance_criteria,
                             sensitivity=sensitivity, source_system=source_system,
                             source_ref=source_ref, priority=priority)

    @server.tool()
    def task_list(project: str = "", status: str = "", attention: str = "",
                  search: str = "", limit: int = 100, offset: int = 0) -> list[dict]:
        """Search the authoritative task store with role-filtered, stable pagination."""
        return store.list(current_principal(), project=project or None, status=status or None,
                          attention=attention or None, search=search or None, limit=limit, offset=offset)

    @server.tool()
    def task_get(task_id: str) -> dict:
        """Read a task's current status, acceptance criteria and evidence."""
        return store.get(current_principal(), task_id)

    @server.tool()
    def task_update(task_id: str, project: str | None = None, title: str | None = None,
                    description: str | None = None, acceptance_criteria: str | None = None,
                    priority: int | None = None, sensitivity: str | None = None,
                    expected_version: int | None = None) -> dict:
        """Operator edits; use expected_version to prevent stale writes. No direct status edits."""
        return store.update(current_principal(), task_id, project=project, title=title,
                            description=description, acceptance_criteria=acceptance_criteria,
                            priority=priority, sensitivity=sensitivity, expected_version=expected_version)

    @server.tool()
    def task_ack(task_id: str, attention: str) -> dict:
        """Mark a captured item unread, seen or needs_discussion (operator only)."""
        return store.acknowledge(current_principal(), task_id, attention)

    @server.tool()
    def task_delegate(task_id: str, owner: str, route: str) -> dict:
        """Delegate to an executor only after criteria; cloud routes require CLOUD_SAFE."""
        return store.delegate(current_principal(), task_id, owner=owner, route=route)

    @server.tool()
    def task_route_suggest(task_id: str) -> dict:
        """Suggest a cost/privacy-aware executor route. No delegation or external call."""
        return suggest_route(store.get(current_principal(), task_id))

    @server.tool()
    def task_delegate_auto(task_id: str) -> dict:
        """Operator-approved deterministic assignment based on a documented routing rule."""
        p = current_principal()
        choice = suggest_route(store.get(p, task_id))
        result = store.delegate(p, task_id, owner=choice["owner"], route=choice["route"])
        return {"task": result, "routing": {**choice, "actually_dispatched": False,
                "assignment_created": True}}

    @server.tool()
    def task_claim(task_id: str) -> dict:
        """Assigned executor starts its own ready task, with an audit entry."""
        return store.claim(current_principal(), task_id)

    @server.tool()
    def task_block(task_id: str, reason: str) -> dict:
        """Assigned worker or operator may block failed work; no status forgery."""
        return store.block(current_principal(), task_id, reason=reason)

    @server.tool()
    def task_submit(task_id: str, summary: str, evidence: list[dict[str, str]]) -> dict:
        """Executor submits test/diff/log/document/manual evidence; state becomes review, NOT done."""
        return store.submit(current_principal(), task_id, summary=summary, evidence=evidence)

    @server.tool()
    def task_verify(task_id: str, passed: bool, check_type: str,
                    check_ref: str, rationale: str) -> dict:
        """INDEPENDENT verifier-only gate. Supply a real check reference and outcome."""
        return store.verify(current_principal(), task_id, passed=passed, check_type=check_type,
                            check_ref=check_ref, rationale=rationale)

    @server.tool()
    def task_audit(task_id: str, limit: int = 50) -> list[dict]:
        """Read this task's append-only event history."""
        return store.audit(current_principal(), task_id, limit)

    @server.tool()
    def task_health() -> dict:
        """Check central database reachability (never reveals tasks)."""
        return store.health()

    return server


def create_app():
    server = create_server()
    allowed_hosts = [x.strip() for x in os.getenv("HKM_ALLOWED_HOSTS", "").split(",") if x.strip()]
    allowed_origins = [x.strip() for x in os.getenv("HKM_ALLOWED_ORIGINS", "").split(",") if x.strip()]
    kwargs = {}
    if allowed_hosts:
        kwargs["transport_security"] = TransportSecuritySettings(
            allowed_hosts=allowed_hosts, allowed_origins=allowed_origins)
    return server.streamable_http_app(stateless_http=True, json_response=True,
                                      host="127.0.0.1", **kwargs)
