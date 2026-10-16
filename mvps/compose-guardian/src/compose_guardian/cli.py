from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from .formats import render
from .rules import scan


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="compose-guardian")
    sub = parser.add_subparsers(dest="command", required=True)
    command = sub.add_parser("scan")
    command.add_argument("compose", type=Path)
    command.add_argument("--format", choices=["json", "markdown", "sarif"], default="json")
    command.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    report = scan(args.compose)
    payload = render(report, args.format)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")
    return 0 if report["status"] in {"PASS", "WARN"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
