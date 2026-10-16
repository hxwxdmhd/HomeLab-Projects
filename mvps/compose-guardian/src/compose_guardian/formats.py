from __future__ import annotations

import json
from typing import Any, Mapping


def to_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# Compose Guardian Report",
        "",
        f"**Status:** {report.get('status')}",
        f"**Source:** `{report.get('source')}`",
        "",
        "| Rule | Service | Severity | Finding | Evidence |",
        "|---|---|---:|---|---|",
    ]
    for item in report.get("findings", []):
        clean = lambda value: str(value).replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {clean(item['rule_id'])} | {clean(item['service'])} | {clean(item['severity'])} | {clean(item['title'])} | {clean(item['evidence'])} |")
    if not report.get("findings"):
        lines.append("| — | — | — | No findings | — |")
    return "\n".join(lines) + "\n"


def to_sarif(report: Mapping[str, Any]) -> dict[str, Any]:
    findings = list(report.get("findings", []))
    unique_rules = {item["rule_id"]: item for item in findings}
    levels = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note", "INFO": "note"}
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "compose-guardian", "version": report.get("version"), "rules": [
                {"id": rule_id, "shortDescription": {"text": item["title"]}, "help": {"text": item["remediation"]}}
                for rule_id, item in sorted(unique_rules.items())
            ]}},
            "results": [{
                "ruleId": item["rule_id"],
                "level": levels[item["severity"]],
                "message": {"text": f"{item['service']}: {item['title']} — {item['evidence']}"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": str(report.get("source", "compose.yml"))}}}],
            } for item in findings],
        }],
    }


def render(report: Mapping[str, Any], format_name: str) -> str:
    if format_name == "json":
        return json.dumps(report, indent=2, sort_keys=True) + "\n"
    if format_name == "markdown":
        return to_markdown(report)
    if format_name == "sarif":
        return json.dumps(to_sarif(report), indent=2, sort_keys=True) + "\n"
    raise ValueError(f"unsupported format: {format_name}")
