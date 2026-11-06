"""Transactional task state, audit and independent verification gate.

Only the verifier role can finish a task. Tool callers do not choose their own identity.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
from uuid import uuid4
from typing import Any
import json

from sqlalchemy import (
    create_engine, Column, String, Text, DateTime, Integer, JSON, ForeignKey,
    UniqueConstraint, select, func, or_, event,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

from .auth import Principal, PolicyError, require_role, require_read, allow_read, allow_executor, cloud_route

Base = declarative_base()
SENSITIVITIES = {"LOCAL_ONLY", "TEAM", "CLOUD_SAFE"}
STATUSES = {"inbox", "ready", "running", "review", "done", "changes_needed", "blocked", "archived"}
ATTENTIONS = {"unread", "seen", "needs_discussion"}
ROUTES = {"local", "codex", "kiro", "hls", "foundry", "cloud", "grok", "perplexity", "chatgpt"}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Task(Base):
    __tablename__ = "hkm_tasks"
    __table_args__ = (UniqueConstraint("source_system", "source_ref", name="uq_hkm_source"),)
    id = Column(String(36), primary_key=True)
    project = Column(String(120), nullable=False, index=True)
    title = Column(String(300), nullable=False)
    description = Column(Text, nullable=False, default="")
    acceptance_criteria = Column(Text, nullable=False, default="")
    status = Column(String(24), nullable=False, default="inbox", index=True)
    attention = Column(String(24), nullable=False, default="unread", index=True)
    sensitivity = Column(String(20), nullable=False, default="LOCAL_ONLY", index=True)
    owner = Column(String(120), nullable=True)
    route = Column(String(24), nullable=False, default="local")
    priority = Column(Integer, nullable=False, default=2)
    source_system = Column(String(60), nullable=True)
    source_ref = Column(String(500), nullable=True)
    source_fingerprint = Column(String(64), nullable=False, index=True)
    evidence = Column(JSON, nullable=False, default=list)
    verification = Column(JSON, nullable=True)
    submitted_by = Column(String(120), nullable=True)
    verified_by = Column(String(120), nullable=True)
    version = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Audit(Base):
    __tablename__ = "hkm_task_audit"
    id = Column(String(36), primary_key=True)
    task_id = Column(String(36), ForeignKey("hkm_tasks.id"), nullable=False, index=True)
    actor = Column(String(120), nullable=False)
    action = Column(String(40), nullable=False)
    details = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


def serialize(task: Task) -> dict[str, Any]:
    return {
        "id": task.id, "project": task.project, "title": task.title,
        "description": task.description, "acceptance_criteria": task.acceptance_criteria,
        "status": task.status, "attention": task.attention,
        "sensitivity": task.sensitivity, "owner": task.owner,
        "route": task.route, "priority": task.priority,
        "source_system": task.source_system, "source_ref": task.source_ref,
        "evidence": task.evidence or [], "verification": task.verification,
        "submitted_by": task.submitted_by, "verified_by": task.verified_by,
        "version": task.version, "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
    }


class TaskStore:
    def __init__(self, database_url: str, *, initialize: bool = True) -> None:
        kwargs: dict[str, Any] = {"pool_pre_ping": True}
        if database_url == "sqlite+pysqlite:///:memory:":
            kwargs["connect_args"] = {"check_same_thread": False}
            kwargs["poolclass"] = StaticPool
        self.engine = create_engine(database_url, **kwargs)
        if database_url.startswith("sqlite"):
            @event.listens_for(self.engine, "connect")
            def _pragma(dbapi_connection: Any, _: Any) -> None:
                dbapi_connection.execute("PRAGMA foreign_keys=ON")
        self.Session = sessionmaker(self.engine, expire_on_commit=False)
        if initialize:
            Base.metadata.create_all(self.engine)

    def health(self) -> dict[str, str]:
        with self.Session() as s:
            s.execute(select(func.count()).select_from(Task)).scalar_one()
        return {"status": "ok", "store": "reachable"}

    def _audit(self, s: Any, task: Task, actor: Principal, action: str, details: dict[str, Any]) -> None:
        s.add(Audit(id=str(uuid4()), task_id=task.id, actor=actor.actor,
                    action=action, details=details, created_at=utcnow()))

    @staticmethod
    def _get_locked(s: Any, task_id: str, p: Principal) -> Task:
        task = s.execute(select(Task).where(Task.id == task_id).with_for_update()).scalar_one_or_none()
        if task is None:
            raise PolicyError("Task not found")
        require_read(p, task.sensitivity)
        return task

    @staticmethod
    def _touch(task: Task) -> None:
        task.updated_at = utcnow()
        task.version += 1

    def capture(self, p: Principal, *, title: str, project: str = "inbox", description: str = "",
                acceptance_criteria: str = "", sensitivity: str = "LOCAL_ONLY",
                source_system: str = "manual", source_ref: str | None = None,
                priority: int = 2) -> dict[str, Any]:
        require_role(p, "admin", "operator")
        title = title.strip()
        project = project.strip()
        if not title or len(title) > 300 or not project or len(project) > 120:
            raise PolicyError("title and project must be nonempty and within limits")
        if sensitivity not in SENSITIVITIES or not 0 <= priority <= 5:
            raise PolicyError("Invalid sensitivity or priority")
        if source_system.strip() == "private_finance" and sensitivity == "CLOUD_SAFE":
            raise PolicyError("Private finance cannot be classified CLOUD_SAFE")
        if len(description) > 50000 or len(acceptance_criteria) > 20000:
            raise PolicyError("Text field too long")
        source_system = source_system.strip() or "manual"
        source_ref = (source_ref or "").strip() or None
        if len(source_system) > 60 or (source_ref and len(source_ref) > 500):
            raise PolicyError("Source fields too long")
        content_fingerprint = sha256(json.dumps([project, title, description, source_system],
                         ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()
        with self.Session.begin() as s:
            existing = None
            if source_ref:
                existing = s.execute(select(Task).where(Task.source_system == source_system,
                            Task.source_ref == source_ref)).scalar_one_or_none()
            else:
                existing = s.execute(select(Task).where(Task.source_fingerprint == content_fingerprint)).scalar_one_or_none()
            if existing:
                require_read(p, existing.sensitivity)
                return {**serialize(existing), "duplicate": True}
            task = Task(id=str(uuid4()), project=project, title=title, description=description,
                acceptance_criteria=acceptance_criteria, sensitivity=sensitivity, priority=priority,
                source_system=source_system, source_ref=source_ref, source_fingerprint=content_fingerprint,
                created_at=utcnow(), updated_at=utcnow(), status="inbox", attention="unread",
                route="local", version=1, evidence=[])
            s.add(task)
            s.flush()  # ensure parent row exists before FK audit insert
            self._audit(s, task, p, "captured", {"source_system": source_system})
            s.flush()
            return {**serialize(task), "duplicate": False}

    def get(self, p: Principal, task_id: str) -> dict[str, Any]:
        with self.Session() as s:
            task = s.get(Task, task_id)
            if not task:
                raise PolicyError("Task not found")
            require_read(p, task.sensitivity)
            return serialize(task)

    def list(self, p: Principal, *, project: str | None = None, status: str | None = None,
             attention: str | None = None, search: str | None = None,
             limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        if not 1 <= limit <= 500 or not 0 <= offset <= 100000:
            raise PolicyError("Invalid pagination: limit 1..500, offset 0..100000")
        if status and status not in STATUSES or attention and attention not in ATTENTIONS:
            raise PolicyError("Invalid filter")
        with self.Session() as s:
            q = select(Task)
            if p.is_cloud:
                q = q.where(Task.sensitivity == "CLOUD_SAFE")
            if project:
                q = q.where(Task.project == project)
            if status:
                q = q.where(Task.status == status)
            if attention:
                q = q.where(Task.attention == attention)
            if search:
                if len(search) > 200:
                    raise PolicyError("Search too long")
                q = q.where(or_(Task.title.ilike(f"%{search}%"), Task.description.ilike(f"%{search}%")))
            tasks = s.execute(q.order_by(Task.priority.desc(), Task.created_at.asc(), Task.id.asc()).offset(offset).limit(limit)).scalars().all()
            return [serialize(t) for t in tasks]

    def update(self, p: Principal, task_id: str, *, project: str | None = None,
               title: str | None = None, description: str | None = None,
               acceptance_criteria: str | None = None, priority: int | None = None,
               sensitivity: str | None = None, expected_version: int | None = None) -> dict[str, Any]:
        require_role(p, "admin", "operator")
        with self.Session.begin() as s:
            task = self._get_locked(s, task_id, p)
            if expected_version is not None and task.version != expected_version:
                raise PolicyError("Version conflict; refresh the task")
            if task.status in {"done", "archived"}:
                raise PolicyError("Closed tasks are immutable")
            patch = {k: v for k, v in dict(project=project, title=title, description=description,
                    acceptance_criteria=acceptance_criteria, priority=priority, sensitivity=sensitivity).items()
                    if v is not None}
            for k, v in patch.items():
                if k in {"title", "project"} and (not v.strip() or len(v) > (300 if k == "title" else 120)):
                    raise PolicyError(f"Invalid {k}")
                if k == "priority" and not 0 <= v <= 5:
                    raise PolicyError("Invalid priority")
                if k == "sensitivity" and v not in SENSITIVITIES:
                    raise PolicyError("Invalid sensitivity")
                if k == "sensitivity" and v == "CLOUD_SAFE" and task.source_system == "private_finance":
                    raise PolicyError("Private finance cannot be classified CLOUD_SAFE")
                if k == "description" and len(v) > 50000 or k == "acceptance_criteria" and len(v) > 20000:
                    raise PolicyError("Text field too long")
            # Promotion is an explicit operator action; this cannot happen through submission.
            if "sensitivity" in patch and patch["sensitivity"] == "CLOUD_SAFE" and cloud_route(task.route):
                if task.source_system == "private_finance":
                    raise PolicyError("Private finance tasks can never be cloud-safe")
            for k, v in patch.items():
                setattr(task, k, v)
            if task.sensitivity != "CLOUD_SAFE" and cloud_route(task.route):
                raise PolicyError("Cannot make a cloud-delegated task private without first routing locally")
            self._touch(task)
            self._audit(s, task, p, "updated", {"fields": sorted(patch)})
            s.flush()
            return serialize(task)

    def acknowledge(self, p: Principal, task_id: str, attention: str) -> dict[str, Any]:
        require_role(p, "admin", "operator")
        if attention not in ATTENTIONS:
            raise PolicyError("Invalid attention state")
        with self.Session.begin() as s:
            task = self._get_locked(s, task_id, p)
            task.attention = attention
            self._touch(task)
            self._audit(s, task, p, "acknowledged", {"attention": attention})
            s.flush()
            return serialize(task)

    def delegate(self, p: Principal, task_id: str, *, owner: str, route: str) -> dict[str, Any]:
        require_role(p, "admin", "operator")
        owner = owner.strip()
        if not owner or len(owner) > 120 or route not in ROUTES:
            raise PolicyError("Invalid owner or route")
        with self.Session.begin() as s:
            task = self._get_locked(s, task_id, p)
            if task.status not in {"inbox", "ready", "changes_needed", "blocked"}:
                raise PolicyError("Task cannot be delegated from this state")
            if cloud_route(route) and task.sensitivity != "CLOUD_SAFE":
                raise PolicyError("Explicitly mark CLOUD_SAFE before cloud delegation")
            if not task.acceptance_criteria.strip():
                raise PolicyError("Acceptance criteria required before delegation")
            task.owner = owner
            task.route = route
            task.status = "ready"
            task.evidence = []
            task.verification = None
            task.submitted_by = None
            task.verified_by = None
            self._touch(task)
            self._audit(s, task, p, "delegated", {"owner": owner, "route": route})
            s.flush()
            return serialize(task)

    def claim(self, p: Principal, task_id: str) -> dict[str, Any]:
        require_role(p, "worker", "cloud_worker")
        with self.Session.begin() as s:
            task = self._get_locked(s, task_id, p)
            if task.status != "ready" or task.owner != p.actor or not allow_executor(p, task.route):
                raise PolicyError("Task not ready or not assigned to this executor/route")
            task.status = "running"
            self._touch(task)
            self._audit(s, task, p, "claimed", {})
            s.flush()
            return serialize(task)

    def block(self, p: Principal, task_id: str, *, reason: str) -> dict[str, Any]:
        """Record a real executor failure; never pretend a failed run is done."""
        require_role(p, "admin", "operator", "worker", "cloud_worker")
        if not reason.strip() or len(reason) > 2000:
            raise PolicyError("A concise nonsecret block reason is required")
        with self.Session.begin() as s:
            task = self._get_locked(s, task_id, p)
            if task.status not in {"running", "ready"}:
                raise PolicyError("Only running or ready work can be blocked")
            if p.role in {"worker", "cloud_worker"}:
                if task.owner != p.actor or not allow_executor(p, task.route):
                    raise PolicyError("Only assigned executor may block work")
            task.status = "blocked"
            task.verification = {"block_reason": reason[:2000], "verdict": "blocked"}
            self._touch(task)
            self._audit(s, task, p, "blocked", {"reason": reason[:250]})
            s.flush()
            return serialize(task)

    def submit(self, p: Principal, task_id: str, *, summary: str,
               evidence: list[dict[str, str]]) -> dict[str, Any]:
        require_role(p, "worker", "cloud_worker")
        if not summary.strip() or len(summary) > 20000:
            raise PolicyError("Result summary is required")
        if not (1 <= len(evidence) <= 20):
            raise PolicyError("At least one evidence reference is required")
        for e in evidence:
            if not isinstance(e, dict) or e.get("type") not in {"test", "diff", "log", "document", "manual"}:
                raise PolicyError("Evidence requires a recognized type")
            if not isinstance(e.get("ref"), str) or not 1 <= len(e["ref"]) <= 1000:
                raise PolicyError("Evidence reference required")
        with self.Session.begin() as s:
            task = self._get_locked(s, task_id, p)
            if task.owner != p.actor or task.status != "running" or not allow_executor(p, task.route):
                raise PolicyError("Only the assigned running executor may submit")
            task.status = "review"
            task.evidence = evidence
            task.submitted_by = p.actor
            task.verification = {"result_summary": summary, "verdict": "pending"}
            self._touch(task)
            self._audit(s, task, p, "submitted", {"evidence_count": len(evidence)})
            s.flush()
            return serialize(task)

    def verify(self, p: Principal, task_id: str, *, passed: bool, check_type: str,
               check_ref: str, rationale: str) -> dict[str, Any]:
        require_role(p, "verifier")
        if check_type not in {"test", "diff", "manual", "command"}:
            raise PolicyError("Invalid independent check type")
        if not check_ref.strip() or len(check_ref) > 1000 or not rationale.strip() or len(rationale) > 5000:
            raise PolicyError("Verification requires independent check reference and rationale")
        with self.Session.begin() as s:
            task = self._get_locked(s, task_id, p)
            if task.status != "review":
                raise PolicyError("Only submitted tasks can be verified")
            if not task.evidence or not task.acceptance_criteria.strip():
                raise PolicyError("Cannot verify without criteria and evidence")
            if p.actor in {task.owner, task.submitted_by}:
                raise PolicyError("Verification must be independent of execution")
            task.status = "done" if passed else "changes_needed"
            task.verified_by = p.actor
            task.verification = {"verdict": "pass" if passed else "fail", "check_type": check_type,
                                 "check_ref": check_ref, "rationale": rationale, "checked_at": utcnow().isoformat()}
            self._touch(task)
            self._audit(s, task, p, "verified", {"verdict": task.verification["verdict"],
                           "check_type": check_type, "check_ref": check_ref})
            s.flush()
            return serialize(task)

    def audit(self, p: Principal, task_id: str, limit: int = 50) -> list[dict[str, Any]]:
        # Never disclose audit metadata of private tasks to remote clients.
        if not 1 <= limit <= 500:
            raise PolicyError("Invalid limit")
        with self.Session() as s:
            task = s.get(Task, task_id)
            if not task:
                raise PolicyError("Task not found")
            require_read(p, task.sensitivity)
            events = s.execute(select(Audit).where(Audit.task_id == task_id).order_by(
                Audit.created_at.desc()).limit(limit)).scalars().all()
            return [{"action": e.action, "actor": e.actor, "details": e.details,
                     "at": e.created_at.isoformat()} for e in events]
