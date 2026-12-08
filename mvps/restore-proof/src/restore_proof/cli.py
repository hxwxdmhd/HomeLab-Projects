from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Sequence

from .core import create_manifest, load_json, verify_files, verify_sqlite, verify_zip


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="restore-proof")
    sub = root.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create-manifest")
    create.add_argument("root", type=Path)
    create.add_argument("--output", type=Path, required=True)
    files = sub.add_parser("verify-files")
    files.add_argument("root", type=Path)
    files.add_argument("--manifest", type=Path, required=True)
    files.add_argument("--output", type=Path)
    archive = sub.add_parser("verify-zip")
    archive.add_argument("archive", type=Path)
    archive.add_argument("--manifest", type=Path, required=True)
    archive.add_argument("--destination", type=Path)
    archive.add_argument("--output", type=Path)
    sqlite = sub.add_parser("verify-sqlite")
    sqlite.add_argument("database", type=Path)
    sqlite.add_argument("--required-table", action="append", default=[])
    sqlite.add_argument("--output", type=Path)
    return root


def emit(report: dict[str, Any], output: Path | None) -> int:
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8") as handle:
            handle.write(payload)
    else:
        print(payload, end="")
    return 0 if report.get("status") in {"PASS", "WARN"} else 2


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.command == "create-manifest":
        data = create_manifest(args.root)
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps(data, indent=2, sort_keys=True) + "\n")
        return 0
    if args.command == "verify-files":
        return emit(verify_files(args.root, load_json(args.manifest)), args.output)
    if args.command == "verify-zip":
        return emit(verify_zip(args.archive, load_json(args.manifest), args.destination), args.output)
    return emit(verify_sqlite(args.database, args.required_table), args.output)


if __name__ == "__main__":
    raise SystemExit(main())
