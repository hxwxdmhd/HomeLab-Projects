from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Mapping


class GateCollectorError(RuntimeError):
    pass


def stable_hash(value: Any) -> str:
    raw = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _same_origin_join(base_url: str, path: str) -> str:
    base = base_url.rstrip("/") + "/"
    joined = urllib.parse.urljoin(base, path.lstrip("/"))
    b = urllib.parse.urlparse(base)
    j = urllib.parse.urlparse(joined)
    if (b.scheme, b.netloc) != (j.scheme, j.netloc):
        raise GateCollectorError("cross-origin OpenAPI path rejected")
    if j.scheme not in {"http", "https"}:
        raise GateCollectorError("unsupported URL scheme")
    return joined


def _get_json(url: str, timeout: float) -> tuple[int, str, Any]:
    request = urllib.request.Request(
        url,
        method="GET",
        headers={"Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        status = int(response.status)
        content_type = response.headers.get("Content-Type", "")
        raw = response.read(8_000_000)
    return status, content_type, json.loads(raw.decode("utf-8"))


def _json_content_type(value: str) -> bool:
    return value.split(";", 1)[0].strip().lower() == "application/json"


def _git(repo: Path, *args: str) -> str:
    process = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        timeout=10,
    )
    if process.returncode:
        raise GateCollectorError(process.stderr.strip() or "git command failed")
    return process.stdout.strip()


def collect_git(repo: Path, branch: str, expected_commit: str) -> dict[str, Any]:
    head = _git(repo, "rev-parse", "HEAD")
    candidate = _git(repo, "rev-parse", branch)
    status = _git(repo, "status", "--porcelain=v1", "--untracked-files=all")
    return {
        "head": head,
        "candidate_branch": branch,
        "candidate_commit": candidate,
        "expected_candidate_commit": expected_commit,
        "candidate_matches_expected": candidate == expected_commit,
        "worktree_clean": status == "",
        "status_sha256": hashlib.sha256(status.encode("utf-8")).hexdigest(),
    }


def _iter_gets(openapi: Mapping[str, Any]):
    paths = openapi.get("paths")
    if not isinstance(paths, Mapping):
        raise GateCollectorError("OpenAPI paths missing")
    for path, item in paths.items():
        if isinstance(path, str) and isinstance(item, Mapping):
            operation = item.get("get")
            if isinstance(operation, Mapping):
                yield path, operation


def _operation_text(path: str, operation: Mapping[str, Any]) -> str:
    tags = operation.get("tags")
    tag_text = " ".join(str(x) for x in tags) if isinstance(tags, list) else ""
    return " ".join(
        [
            path,
            str(operation.get("operationId") or ""),
            str(operation.get("summary") or ""),
            str(operation.get("description") or ""),
            tag_text,
        ]
    ).lower()


def discover_routes(openapi: Mapping[str, Any]) -> dict[str, list[str]]:
    health: set[str] = set()
    agent_runs: set[str] = set()
    approvals: set[str] = set()

    for path, operation in _iter_gets(openapi):
        text = _operation_text(path, operation)
        if (
            path.lower().rstrip("/")
            in {"/health", "/api/health", "/api/v1/health"}
            or re.search(r"\bhealth\b", text)
        ):
            health.add(path)
        if (
            "agent-runs" in path.lower()
            or "agent_runs" in text
            or "agent runs" in text
        ):
            agent_runs.add(path)
        if "approval" in text:
            approvals.add(path)

    return {
        "health_get_paths": sorted(health),
        "agent_runs_get_paths": sorted(agent_runs),
        "approval_get_paths": sorted(approvals),
    }


def _query_parameter_names(openapi: Mapping[str, Any], path: str) -> list[str]:
    item = (openapi.get("paths") or {}).get(path, {})
    if not isinstance(item, Mapping):
        return []
    names: set[str] = set()
    sources = [item.get("parameters")]
    operation = item.get("get")
    if isinstance(operation, Mapping):
        sources.append(operation.get("parameters"))
    for source in sources:
        if isinstance(source, list):
            for parameter in source:
                if (
                    isinstance(parameter, Mapping)
                    and parameter.get("in") == "query"
                    and isinstance(parameter.get("name"), str)
                ):
                    names.add(parameter["name"])
    return sorted(names)


def _fill_single_id_path(path: str, identifier: str) -> str | None:
    parameters = re.findall(r"{([^{}]+)}", path)
    if not parameters:
        return path
    if len(parameters) != 1:
        return None
    name = parameters[0].lower()
    if "approval" not in name and name != "id":
        return None
    return path.replace(
        "{" + parameters[0] + "}",
        urllib.parse.quote(identifier, safe=""),
    )


def _find_approval(value: Any, approval_id: str) -> Mapping[str, Any] | None:
    if isinstance(value, Mapping):
        for key in ("id", "approval_id", "approvalId", "name"):
            if value.get(key) == approval_id:
                return value
        for child in value.values():
            found = _find_approval(child, approval_id)
            if found is not None:
                return found
    elif isinstance(value, list):
        for child in value:
            found = _find_approval(child, approval_id)
            if found is not None:
                return found
    return None


def observe_approval(
    base_url: str,
    openapi: Mapping[str, Any],
    approval_id: str,
    timeout: float,
) -> dict[str, Any]:
    observations = []
    found = None
    source_path = None

    for path in discover_routes(openapi)["approval_get_paths"]:
        filled = _fill_single_id_path(path, approval_id)
        if filled is None:
            observations.append(
                {"path": path, "result": "SKIPPED_UNSUPPORTED_PARAMETERS"}
            )
            continue
        try:
            status, content_type, body = _get_json(
                _same_origin_join(base_url, filled), timeout
            )
            observations.append(
                {
                    "path": path,
                    "status": status,
                    "content_type": content_type,
                    "body_sha256": stable_hash(body),
                }
            )
            if status == 200 and _json_content_type(content_type):
                found = _find_approval(body, approval_id)
                if found is not None:
                    source_path = path
                    break
        except Exception as exc:
            observations.append({"path": path, "error": type(exc).__name__})

    states = {}
    if isinstance(found, Mapping):
        for key in ("state", "status", "approval_state", "approvalStatus"):
            if key in found:
                states[key] = found[key]

    return {
        "approval_id": approval_id,
        "record_found": found is not None,
        "record_source_path": source_path,
        "record_sha256": stable_hash(found) if found is not None else None,
        "observed_state_fields": states,
        "observations": observations,
        "execution_authority_claimed": False,
        "note": (
            "Observation only. Executable approval semantics remain owned by the "
            "existing canonical HLS promotion authority."
        ),
    }


def _probe(
    base_url: str,
    path: str,
    params: Mapping[str, str] | None,
    timeout: float,
) -> dict[str, Any]:
    url = _same_origin_join(base_url, path)
    if params:
        url += "?" + urllib.parse.urlencode(params)
    try:
        status, content_type, body = _get_json(url, timeout)
        return {
            "path": path,
            "params": dict(params or {}),
            "status": status,
            "content_type": content_type,
            "json_parse_ok": True,
            "body_sha256": stable_hash(body),
        }
    except Exception as exc:
        return {
            "path": path,
            "params": dict(params or {}),
            "json_parse_ok": False,
            "error": type(exc).__name__,
        }


def _parse_filters(values: list[str]) -> dict[str, str]:
    filters = {}
    for value in values:
        if "=" not in value:
            raise GateCollectorError(f"invalid filter: {value}")
        name, raw = value.split("=", 1)
        name = name.strip()
        if not name or name in filters:
            raise GateCollectorError(f"invalid/duplicate filter: {name}")
        filters[name] = raw
    return filters


def collect(args: argparse.Namespace) -> dict[str, Any]:
    report: dict[str, Any] = {
        "schema_version": 2,
        "type": "HLS_PR83_LIVE_GATE_EVIDENCE",
        "approval_id": args.approval_id,
        "candidate_branch": args.candidate_branch,
        "expected_candidate_commit": args.candidate_commit,
        "mutation_performed": False,
        "network_methods_used": ["GET"],
    }

    try:
        report["git"] = collect_git(
            Path(args.repo),
            args.candidate_branch,
            args.candidate_commit,
        )
    except Exception as exc:
        report["git"] = {
            "error": type(exc).__name__,
            "detail_sha256": stable_hash(str(exc)),
        }

    try:
        status, content_type, openapi = _get_json(
            _same_origin_join(
                args.control_plane_base_url,
                args.openapi_path,
            ),
            args.timeout,
        )
        if (
            status != 200
            or not _json_content_type(content_type)
            or not isinstance(openapi, Mapping)
        ):
            raise GateCollectorError(
                "live OpenAPI was not a 200 application/json object"
            )
    except Exception as exc:
        report.update(
            {
                "host_access": False,
                "verdict": "BLOCKED_HOST_ACCESS",
                "openapi": {
                    "error": type(exc).__name__,
                    "detail_sha256": stable_hash(str(exc)),
                },
                "next_action": (
                    "Run this read-only collector on the authorized Windows HLS host "
                    "or another authorized location that can reach the live Control Plane."
                ),
            }
        )
        return report

    report["host_access"] = True
    report["openapi"] = {
        "status": status,
        "content_type": content_type,
        "sha256": stable_hash(openapi),
    }

    routes = discover_routes(openapi)
    report["discovery"] = routes
    report["approval"] = observe_approval(
        args.control_plane_base_url,
        openapi,
        args.approval_id,
        args.timeout,
    )

    report["health_probes"] = [
        _probe(args.control_plane_base_url, path, None, args.timeout)
        for path in routes["health_get_paths"][:3]
    ]

    agent_paths = routes["agent_runs_get_paths"]
    if len(agent_paths) != 1:
        reason = f"EXPECTED_ONE_AGENT_RUNS_GET_FOUND_{len(agent_paths)}"
        report["agent_runs_list"] = {"status": "NOT_RUN", "reason": reason}
        report["agent_runs_multi_parameter"] = {
            "status": "NOT_RUN",
            "reason": reason,
        }
    else:
        path = agent_paths[0]
        declared_filters = _query_parameter_names(openapi, path)

        report["agent_runs_list"] = _probe(
            args.control_plane_base_url,
            path,
            {"limit": "20"} if "limit" in declared_filters else None,
            args.timeout,
        )

        filters = _parse_filters(args.agent_runs_filter)
        invalid = sorted(set(filters) - set(declared_filters))
        if invalid:
            report["agent_runs_multi_parameter"] = {
                "status": "NOT_RUN",
                "reason": "FILTER_NOT_DECLARED_IN_LIVE_OPENAPI",
                "invalid_filter_names": invalid,
                "allowed_filter_names": declared_filters,
            }
        elif len(filters) < 2:
            report["agent_runs_multi_parameter"] = {
                "status": "NOT_RUN",
                "reason": (
                    "REQUIRES_AT_LEAST_TWO_EXPLICIT_LIVE_OPENAPI_FILTERS"
                ),
                "allowed_filter_names": declared_filters,
            }
        else:
            report["agent_runs_multi_parameter"] = _probe(
                args.control_plane_base_url,
                path,
                filters,
                args.timeout,
            )

    report["verdict"] = "READ_ONLY_PR83_GATE_EVIDENCE_COLLECTED"
    report["next_action"] = (
        "Review the observed APR-PROMOTE-CP83 record through the existing HLS "
        "promotion authority. This collector never promotes and never infers "
        "execution authority from a status string."
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=r"G:\Homelab")
    parser.add_argument(
        "--control-plane-base-url",
        default="http://127.0.0.1:8090",
    )
    parser.add_argument("--openapi-path", default="/openapi.json")
    parser.add_argument(
        "--candidate-branch",
        default="hermes/unblock-cp83-20260825-1040",
    )
    parser.add_argument(
        "--candidate-commit",
        default="d90a99e752ffa68d7d8a5798939fd57b68fc41c0",
    )
    parser.add_argument("--approval-id", default="APR-PROMOTE-CP83")
    parser.add_argument("--agent-runs-filter", action="append", default=[])
    parser.add_argument("--timeout", type=float, default=8.0)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    report = collect(args)
    output = json.dumps(report, indent=2, ensure_ascii=False)
    Path(args.out).write_text(output + "\n", encoding="utf-8")
    print(output)
    raise SystemExit(0 if report.get("host_access") else 2)


if __name__ == "__main__":
    main()
