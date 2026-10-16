from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import stat
import tempfile
import time
import zipfile
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterator, Mapping

from . import __version__

BUFFER = 1024 * 1024


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(BUFFER), b""):
            digest.update(block)
    return digest.hexdigest()


def create_manifest(root: Path) -> dict[str, Any]:
    root = root.resolve()
    files: list[dict[str, Any]] = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"symlink rejected: {path}")
        if path.is_file():
            relative = path.relative_to(root).as_posix()
            files.append({"path": relative, "size": path.stat().st_size, "sha256": sha256_file(path)})
    return {"format": "restore-proof-manifest-v1", "generated_at": utc_now(), "root_name": root.name, "files": files}


def verify_manifest(root: Path, manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    root = root.resolve()
    results: list[dict[str, Any]] = []
    entries = manifest.get("files")
    if not isinstance(entries, list):
        raise ValueError("manifest files must be an array")
    for entry in entries:
        relative = Path(str(entry["path"]))
        target = (root / relative).resolve()
        try:
            target.relative_to(root)
        except ValueError as exc:
            raise ValueError(f"manifest path escapes root: {relative}") from exc
        if not target.exists() or not target.is_file() or target.is_symlink():
            results.append({"path": relative.as_posix(), "status": "FAIL", "reason": "missing-or-unsafe"})
            continue
        actual_size = target.stat().st_size
        actual_hash = sha256_file(target)
        expected_size = int(entry["size"])
        expected_hash = str(entry["sha256"])
        status = "PASS" if (actual_size == expected_size and actual_hash == expected_hash) else "FAIL"
        results.append({
            "path": relative.as_posix(),
            "status": status,
            "expected_size": expected_size,
            "actual_size": actual_size,
            "expected_sha256": expected_hash,
            "actual_sha256": actual_hash,
        })
    expected_paths = {str(item["path"]) for item in entries}
    actual_paths = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and not p.is_symlink()}
    for extra in sorted(actual_paths - expected_paths):
        results.append({"path": extra, "status": "WARN", "reason": "unexpected-file"})
    return results


def _zip_member_is_symlink(info: zipfile.ZipInfo) -> bool:
    mode = (info.external_attr >> 16) & 0xFFFF
    return stat.S_ISLNK(mode)


def safe_extract_zip(archive: Path, destination: Path) -> list[str]:
    destination = destination.resolve()
    extracted: list[str] = []
    with zipfile.ZipFile(archive) as bundle:
        for info in bundle.infolist():
            member = Path(info.filename)
            if member.is_absolute() or ".." in member.parts or _zip_member_is_symlink(info):
                raise ValueError(f"unsafe ZIP member: {info.filename}")
            target = (destination / member).resolve()
            try:
                target.relative_to(destination)
            except ValueError as exc:
                raise ValueError(f"ZIP member escapes destination: {info.filename}") from exc
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(info, "r") as source, target.open("xb") as output:
                shutil.copyfileobj(source, output, BUFFER)
            extracted.append(member.as_posix())
    return extracted


@contextmanager
def isolated_destination(destination: Path | None = None) -> Iterator[Path]:
    if destination is None:
        with tempfile.TemporaryDirectory(prefix="restore-proof-") as temp:
            yield Path(temp)
        return
    destination = destination.resolve()
    if destination.exists() and any(destination.iterdir()):
        raise ValueError("explicit destination must be empty")
    destination.mkdir(parents=True, exist_ok=True)
    yield destination


def verify_files(root: Path, manifest: Mapping[str, Any]) -> dict[str, Any]:
    started = time.perf_counter()
    findings = verify_manifest(root, manifest)
    status = "FAIL" if any(item["status"] == "FAIL" for item in findings) else ("WARN" if any(item["status"] == "WARN" for item in findings) else "PASS")
    return {
        "tool": "restore-proof",
        "version": __version__,
        "generated_at": utc_now(),
        "status": status,
        "kind": "files",
        "source": str(root),
        "duration_seconds": round(time.perf_counter() - started, 6),
        "findings": findings,
        "limitations": ["Application-level consistency is not inferred from file hashes."],
    }


def verify_zip(archive: Path, manifest: Mapping[str, Any], destination: Path | None = None) -> dict[str, Any]:
    started = time.perf_counter()
    with isolated_destination(destination) as target:
        extracted = safe_extract_zip(archive, target)
        findings = verify_manifest(target, manifest)
    status = "FAIL" if any(item["status"] == "FAIL" for item in findings) else ("WARN" if any(item["status"] == "WARN" for item in findings) else "PASS")
    return {
        "tool": "restore-proof",
        "version": __version__,
        "generated_at": utc_now(),
        "status": status,
        "kind": "zip",
        "source": str(archive),
        "extracted_entries": len(extracted),
        "duration_seconds": round(time.perf_counter() - started, 6),
        "findings": findings,
        "cleanup": "automatic" if destination is None else "operator-managed",
        "limitations": ["ZIP validation does not prove application-level consistency."],
    }


def verify_sqlite(database: Path, required_tables: list[str]) -> dict[str, Any]:
    started = time.perf_counter()
    findings: list[dict[str, Any]] = []
    uri = f"file:{database.resolve().as_posix()}?mode=ro"
    try:
        connection = sqlite3.connect(uri, uri=True)
        try:
            integrity = str(connection.execute("PRAGMA integrity_check").fetchone()[0])
            findings.append({"check": "integrity_check", "status": "PASS" if integrity == "ok" else "FAIL", "actual": integrity})
            tables = {str(row[0]) for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for table in required_tables:
                findings.append({"check": f"table:{table}", "status": "PASS" if table in tables else "FAIL", "actual": table in tables})
        finally:
            connection.close()
    except sqlite3.Error as exc:
        findings.append({"check": "open_read_only", "status": "FAIL", "error": str(exc)})
    status = "PASS" if findings and all(item["status"] == "PASS" for item in findings) else "FAIL"
    return {
        "tool": "restore-proof",
        "version": __version__,
        "generated_at": utc_now(),
        "status": status,
        "kind": "sqlite",
        "source": str(database),
        "duration_seconds": round(time.perf_counter() - started, 6),
        "findings": findings,
        "limitations": ["Read-only SQLite checks do not exercise the full application."],
    }


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("JSON input must be an object")
    return value
