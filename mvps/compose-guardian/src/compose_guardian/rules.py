from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable, Mapping

import yaml

from . import __version__

SECRET_KEY = re.compile(r"(?:PASSWORD|PASSWD|TOKEN|SECRET|API[_-]?KEY|PRIVATE[_-]?KEY|CREDENTIAL)", re.IGNORECASE)
DIGEST = re.compile(r"@sha256:[0-9a-f]{64}$")


@dataclass(frozen=True)
class Finding:
    rule_id: str
    service: str
    severity: str
    title: str
    evidence: str
    remediation: str


def _finding(rule_id: str, service: str, severity: str, title: str, evidence: str, remediation: str) -> Finding:
    return Finding(rule_id, service, severity, title, evidence, remediation)


def _environment_keys(value: Any) -> Iterable[str]:
    if isinstance(value, Mapping):
        yield from (str(key) for key in value)
    elif isinstance(value, list):
        for item in value:
            yield str(item).split("=", 1)[0]


def _host_port(entry: Any) -> str | None:
    if isinstance(entry, int):
        return str(entry)
    if isinstance(entry, str):
        parts = entry.split(":")
        return parts[-2] if len(parts) >= 2 else parts[0]
    if isinstance(entry, Mapping) and "published" in entry:
        return str(entry["published"])
    return None


def audit_service(name: str, service: Mapping[str, Any]) -> list[Finding]:
    findings: list[Finding] = []
    image = str(service.get("image", ""))
    if not image and "build" not in service:
        findings.append(_finding("CG001", name, "HIGH", "No image or build source", "service has neither image nor build", "Specify an immutable build source or image."))
    if image:
        if image.endswith(":latest") or (":" not in image.rsplit("/", 1)[-1] and "@" not in image):
            findings.append(_finding("CG002", name, "HIGH", "Mutable image tag", image, "Pin a version and, for production, an image digest."))
        if not DIGEST.search(image):
            findings.append(_finding("CG003", name, "LOW", "Image digest not pinned", image, "Pin the reviewed image by sha256 digest."))
    if bool(service.get("privileged")):
        findings.append(_finding("CG004", name, "CRITICAL", "Privileged container", "privileged: true", "Remove privileged mode and grant only required capabilities."))
    if str(service.get("network_mode", "")) == "host":
        findings.append(_finding("CG005", name, "HIGH", "Host network enabled", "network_mode: host", "Use a dedicated Compose network."))
    if str(service.get("pid", "")) == "host":
        findings.append(_finding("CG006", name, "HIGH", "Host PID namespace enabled", "pid: host", "Use the container PID namespace."))
    user = str(service.get("user", ""))
    if not user or user in {"0", "root", "0:0"}:
        findings.append(_finding("CG007", name, "MEDIUM", "Non-root user not proven", f"user={user or '<unset>'}", "Set a numeric non-root UID:GID and harden the image USER."))
    if "healthcheck" not in service:
        findings.append(_finding("CG008", name, "MEDIUM", "Health check missing", "healthcheck is absent", "Add an application-relevant health check."))
    if str(service.get("restart", "")) not in {"always", "unless-stopped", "on-failure"}:
        findings.append(_finding("CG009", name, "LOW", "Restart policy missing or weak", f"restart={service.get('restart', '<unset>')}", "Set an intentional restart policy."))
    limits = service.get("deploy", {}).get("resources", {}).get("limits", {}) if isinstance(service.get("deploy"), Mapping) else {}
    if not limits and not service.get("mem_limit") and not service.get("cpus"):
        findings.append(_finding("CG010", name, "MEDIUM", "Resource limits absent", "no CPU or memory limit found", "Define tested CPU and memory limits."))
    volumes = service.get("volumes", [])
    for volume in volumes if isinstance(volumes, list) else []:
        source = str(volume.get("source", "")) if isinstance(volume, Mapping) else str(volume).split(":", 1)[0]
        if source in {"/var/run/docker.sock", "//var/run/docker.sock"} or source.endswith("docker.sock"):
            findings.append(_finding("CG011", name, "CRITICAL", "Docker socket mounted", str(volume), "Remove the socket or use a narrow authenticated proxy."))
    for key in _environment_keys(service.get("environment", {})):
        if SECRET_KEY.search(key):
            findings.append(_finding("CG012", name, "HIGH", "Secret-like environment key", key, "Use Compose secrets or a secret-reference mechanism."))
    ports = service.get("ports", [])
    for port in ports if isinstance(ports, list) else []:
        published = _host_port(port)
        if published:
            raw = str(port)
            if not raw.startswith("127.0.0.1:") and not (isinstance(port, Mapping) and str(port.get("host_ip", "")) in {"127.0.0.1", "::1"}):
                findings.append(_finding("CG013", name, "MEDIUM", "Host port may bind broadly", raw, "Bind administrative ports to loopback or place them behind a governed reverse proxy."))
    if not bool(service.get("read_only")):
        findings.append(_finding("CG014", name, "LOW", "Root filesystem writable", "read_only is absent or false", "Set read_only: true and mount explicit writable paths."))
    cap_add = service.get("cap_add", [])
    if cap_add:
        findings.append(_finding("CG015", name, "HIGH", "Linux capabilities added", str(cap_add), "Remove added capabilities or document the minimum set."))
    cap_drop = {str(item) for item in service.get("cap_drop", [])} if isinstance(service.get("cap_drop", []), list) else set()
    if "ALL" not in cap_drop:
        findings.append(_finding("CG016", name, "LOW", "Capabilities not dropped by default", str(sorted(cap_drop)), "Drop ALL and add back only required capabilities."))
    security_opt = {str(item) for item in service.get("security_opt", [])} if isinstance(service.get("security_opt", []), list) else set()
    if not any(item.startswith("no-new-privileges") for item in security_opt):
        findings.append(_finding("CG017", name, "MEDIUM", "No-new-privileges missing", str(sorted(security_opt)), "Set security_opt: [no-new-privileges:true]."))
    if service.get("stdin_open") or service.get("tty"):
        findings.append(_finding("CG018", name, "LOW", "Interactive terminal enabled", "stdin_open or tty enabled", "Disable interactive terminal settings for unattended services."))
    if service.get("devices"):
        findings.append(_finding("CG019", name, "HIGH", "Host devices exposed", str(service.get("devices")), "Expose only unavoidable devices and document the trust boundary."))
    if service.get("env_file"):
        findings.append(_finding("CG020", name, "INFO", "External environment file used", str(service.get("env_file")), "Ensure files are excluded from Git and contain no long-lived production secrets."))
    return findings


def load_compose(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict) or not isinstance(value.get("services"), dict):
        raise ValueError("Compose document must contain a services mapping")
    return value


def scan(path: Path) -> dict[str, Any]:
    compose = load_compose(path)
    findings: list[Finding] = []
    for name, service in sorted(compose["services"].items()):
        if not isinstance(service, Mapping):
            findings.append(_finding("CG000", str(name), "HIGH", "Invalid service definition", type(service).__name__, "Use a service mapping."))
        else:
            findings.extend(audit_service(str(name), service))
    high = {"CRITICAL", "HIGH"}
    status = "FAIL" if any(item.severity in high for item in findings) else ("WARN" if findings else "PASS")
    return {
        "tool": "compose-guardian",
        "version": __version__,
        "generated_at": datetime.now(UTC).isoformat(),
        "source": str(path),
        "status": status,
        "summary": {severity: sum(1 for item in findings if item.severity == severity) for severity in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO")},
        "findings": [asdict(item) for item in findings],
        "limitations": ["Static Compose analysis; image contents and runtime state were not inspected."],
    }
