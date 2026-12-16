"""Local-only process-family and RSS aggregation."""
from __future__ import annotations

import json
import re
from collections.abc import Iterable
from datetime import datetime, timezone

SCHEMA = "resource-inventory.v1"
MAX_PROCESSES = 100_000
FAMILIES = frozenset({"python", "node", "n8n", "dagu", "docker", "ollama",
                      "powershell", "pwsh", "cmd", "bun"})


def family(name: str) -> str | None:
    name = name.lower().removesuffix(".exe")
    if name == "py" or re.fullmatch(r"pythonw?(?:\d+(?:\.\d+)*)?", name):
        return "python"
    return name if name in FAMILIES else None


def _report(status: str, issues: list[str], groups: dict | None) -> dict:
    return {"schema": SCHEMA, "taken_utc": datetime.now(timezone.utc).isoformat(),
            "status": status, "issues": issues, "families": groups}


def summarize(rows: Iterable[tuple[str | None, int | None]],
              *, limit: int = MAX_PROCESSES) -> dict:
    if type(limit) is not int or not 1 <= limit <= MAX_PROCESSES:
        raise ValueError("invalid process limit")
    groups: dict[str, dict[str, int]] = {}
    missing_memory = False
    for index, (name, rss) in enumerate(rows):
        if index >= limit:
            return _report("PARTIAL", ["PROCESS_LIMIT"], None)
        if not isinstance(name, str) or not name.strip():
            return _report("PARTIAL", ["PROCESS_INCOMPLETE"], None)
        group = family(name)
        if group is None:
            continue
        stats = groups.setdefault(group, {"count": 0, "observed_rss_bytes": 0,
                                          "rss_samples_missing": 0})
        stats["count"] += 1
        if type(rss) is int and rss >= 0:
            stats["observed_rss_bytes"] += rss
        else:
            stats["rss_samples_missing"] += 1
            missing_memory = True
    return _report("PARTIAL" if missing_memory else "OK",
                   ["MEMORY_INCOMPLETE"] if missing_memory else [], groups)


def collect() -> dict:
    try:
        import psutil
    except ImportError:
        return _report("PARTIAL", ["PSUTIL_UNAVAILABLE"], None)

    def rows():
        for proc in psutil.process_iter(["name", "memory_info"], ad_value=None):
            name = proc.info.get("name")
            memory = proc.info.get("memory_info")
            yield name, getattr(memory, "rss", None)

    try:
        return summarize(rows())
    except (psutil.Error, OSError):
        return _report("PARTIAL", ["PROCESS_INCOMPLETE"], None)


def main() -> int:
    result = collect()
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
