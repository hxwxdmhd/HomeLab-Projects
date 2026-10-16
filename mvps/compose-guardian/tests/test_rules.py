from pathlib import Path

from compose_guardian.formats import render, to_sarif
from compose_guardian.rules import audit_service, scan


def test_dangerous_service_has_critical_findings() -> None:
    findings = audit_service("bad", {"image": "demo:latest", "privileged": True, "volumes": ["/var/run/docker.sock:/var/run/docker.sock"]})
    ids = {item.rule_id for item in findings}
    assert {"CG002", "CG004", "CG011"}.issubset(ids)


def test_hardened_service_avoids_high_findings() -> None:
    service = {
        "image": "example/web@sha256:" + "a" * 64,
        "user": "1000:1000",
        "healthcheck": {"test": ["CMD", "true"]},
        "restart": "unless-stopped",
        "read_only": True,
        "cap_drop": ["ALL"],
        "security_opt": ["no-new-privileges:true"],
        "deploy": {"resources": {"limits": {"memory": "128M", "cpus": "0.5"}}},
        "ports": ["127.0.0.1:8080:8080"],
    }
    assert not [item for item in audit_service("web", service) if item.severity in {"CRITICAL", "HIGH"}]


def test_scan_and_sarif(tmp_path: Path) -> None:
    compose = tmp_path / "compose.yml"
    compose.write_text("services:\n  x:\n    image: demo:latest\n", encoding="utf-8")
    report = scan(compose)
    assert report["status"] == "FAIL"
    sarif = to_sarif(report)
    assert sarif["version"] == "2.1.0"
    assert "Compose Guardian Report" in render(report, "markdown")
