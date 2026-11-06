"""Authorization policy. Never infer identity from model-provided tool parameters."""
from dataclasses import dataclass
import hmac
import os


class PolicyError(ValueError):
    pass


@dataclass(frozen=True)
class Principal:
    role: str
    actor: str

    @property
    def is_cloud(self) -> bool:
        return self.role in {"cloud_reader", "cloud_worker"}


ROLE_ENV = {
    "admin": "HKM_ADMIN_TOKEN",
    "operator": "HKM_OPERATOR_TOKEN",
    "worker": "HKM_WORKER_TOKEN",
    "verifier": "HKM_VERIFIER_TOKEN",
    "cloud_worker": "HKM_CLOUD_WORKER_TOKEN",
    "cloud_reader": "HKM_CLOUD_READER_TOKEN",
}


def validate_tokens() -> None:
    values = [os.getenv(name, "") for name in ROLE_ENV.values()]
    present = [v for v in values if v]
    if not present or any(len(v) < 32 for v in present):
        raise RuntimeError("Configure nonempty random bearer tokens of >=32 characters in .env")
    if len(present) != len(set(present)):
        raise RuntimeError("Every role must have a distinct bearer token")


def principal_from_token(token: str) -> Principal | None:
    # Constant-time comparison for all configured role tokens.
    result: Principal | None = None
    for role, env_name in ROLE_ENV.items():
        configured = os.getenv(env_name, "")
        if configured and hmac.compare_digest(token, configured):
            result = Principal(role=role, actor=role)
    return result


def require_role(p: Principal, *roles: str) -> None:
    if p.role not in roles:
        raise PolicyError(f"Role {p.role} cannot perform this operation")


def allow_read(p: Principal, sensitivity: str) -> bool:
    return (not p.is_cloud) or sensitivity == "CLOUD_SAFE"


def require_read(p: Principal, sensitivity: str) -> None:
    if not allow_read(p, sensitivity):
        # Do not expose existence or metadata of private items.
        raise PolicyError("Task not found")


def allow_executor(p: Principal, route: str) -> bool:
    if p.role == "cloud_worker":
        return route in {"foundry", "cloud", "grok", "perplexity", "chatgpt"}
    if p.role == "worker":
        return route in {"local", "codex", "kiro", "hls"}
    return False


def cloud_route(route: str) -> bool:
    return route in {"foundry", "cloud", "grok", "perplexity", "chatgpt"}
