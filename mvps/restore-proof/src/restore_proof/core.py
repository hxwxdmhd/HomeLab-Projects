from __future__ import annotations

import hashlib
import json
import sqlite3
import stat
import tempfile
import time
import zipfile
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, Iterator, Mapping

from . import __version__

BUFFER = 1024 * 1024
MAX_ZIP_MEMBERS = 10000
MAX_ZIP_MEMBER_BYTES = 256 * 1024 * 1024
MAX_ZIP_TOTAL_BYTES = 1024 * 1024 * 1024


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(BUFFER), b""):
            digest.update(block)
    return digest.hexdigest()


def _is_link(path: Path) -> bool:
    return path.is_symlink() or bool(getattr(path, "is_junction", lambda: False)())


def _windows_reserved(part: str) -> bool:
    stem = part.split(".", 1)[0].rstrip(" ").upper()
    return stem in {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"} or (
        len(stem) == 4 and stem[:3] in {"COM", "LPT"}
        and stem[3] in "123456789¹²³"
    )


def _relative_member(name: str) -> Path:
    # Treat ZIP and manifest names as portable POSIX paths, not host paths.
    windows = PureWindowsPath(name)
    parts = name.rstrip("/").split("/")
    if (not name or "\\" in name or windows.drive or windows.root
            or PurePosixPath(name).is_absolute()
            or any(p in {"", ".", ".."} or ":" in p or p.endswith((" ", "."))
                   or _windows_reserved(p) for p in parts)):
        raise ValueError(f"unsafe path escapes or is ambiguous: {name!r}")
    return Path(*parts)


def _checked_target(root: Path, relative: Path) -> Path:
    target = root
    for part in relative.parts:
        target = target / part
        if _is_link(target):
            raise ValueError(f"unsafe link in path: {relative}")
    if not target.resolve().is_relative_to(root):
        raise ValueError(f"path escapes root: {relative}")
    return target


def create_manifest(root: Path) -> dict[str, Any]:
    if _is_link(root):
        raise ValueError("unsafe root link")
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("root must be a directory")
    files: list[dict[str, Any]] = []
    seen: set[str] = set()
    for path in sorted(root.rglob("*")):
        if _is_link(path):
            raise ValueError(f"symlink rejected: {path}")
        if path.is_file():
            relative = _relative_member(path.relative_to(root).as_posix()).as_posix()
            key = relative.casefold()
            if key in seen:
                raise ValueError("duplicate manifest path")
            seen.add(key)
            files.append({"path": relative, "size": path.stat().st_size, "sha256": sha256_file(path)})
    return {"format": "restore-proof-manifest-v1", "generated_at": utc_now(), "root_name": root.name, "files": files}


def verify_manifest(root: Path, manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    if _is_link(root):
        raise ValueError("unsafe root link")
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("root must be a directory")
    results: list[dict[str, Any]] = []
    entries = manifest.get("files")
    if not isinstance(entries, list):
        raise ValueError("manifest files must be an array")
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            raise ValueError("invalid manifest entry")
        relative = _relative_member(entry["path"])
        key = relative.as_posix().casefold()
        if key in seen:
            raise ValueError("duplicate manifest path")
        seen.add(key)
        target = _checked_target(root, relative)
        if not target.exists() or not target.is_file():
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
    actual_paths = set()
    for p in root.rglob("*"):
        if _is_link(p):
            raise ValueError(f"unsafe link in restore tree: {p.relative_to(root)}")
        if p.is_file():
            actual_paths.add(p.relative_to(root).as_posix())
    for extra in sorted(actual_paths - expected_paths):
        results.append({"path": extra, "status": "WARN", "reason": "unexpected-file"})
    return results


def _zip_member_is_symlink(info: zipfile.ZipInfo) -> bool:
    mode = (info.external_attr >> 16) & 0xFFFF
    return stat.S_ISLNK(mode)


def safe_extract_zip(
    archive: Path, destination: Path, *,
    max_members: int = MAX_ZIP_MEMBERS,
    max_member_bytes: int = MAX_ZIP_MEMBER_BYTES,
    max_total_bytes: int = MAX_ZIP_TOTAL_BYTES,
) -> list[str]:
    if min(max_members, max_member_bytes, max_total_bytes) <= 0:
        raise ValueError("ZIP limits must be positive")
    if _is_link(destination):
        raise ValueError("unsafe destination link")
    destination = destination.resolve()
    extracted: list[str] = []
    with zipfile.ZipFile(archive) as bundle:
        members = bundle.infolist()
        if len(members) > max_members:
            raise ValueError("ZIP member limit exceeded")
        planned = []
        seen: set[str] = set()
        total = 0
        # Validate all members before creating output.
        for info in members:
            member = _relative_member(info.filename)
            key = member.as_posix().casefold()
            if key in seen or _zip_member_is_symlink(info):
                raise ValueError(f"unsafe or duplicate ZIP member: {info.filename}")
            seen.add(key)
            if info.file_size < 0 or info.file_size > max_member_bytes:
                raise ValueError("ZIP member size limit exceeded")
            total += info.file_size
            if total > max_total_bytes:
                raise ValueError("ZIP total size limit exceeded")
            planned.append((info, member))
        written = 0
        for info, member in planned:
            target = _checked_target(destination, member)
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            size = 0
            with bundle.open(info, "r") as source, target.open("xb") as output:
                for block in iter(lambda: source.read(BUFFER), b""):
                    size += len(block)
                    written += len(block)
                    if size > max_member_bytes or written > max_total_bytes:
                        raise ValueError("ZIP expansion limit exceeded")
                    output.write(block)
            if size != info.file_size:
                raise ValueError("ZIP member size mismatch")
            extracted.append(member.as_posix())
    return extracted


@contextmanager
def isolated_destination(destination: Path | None = None) -> Iterator[Path]:
    if destination is None:
        with tempfile.TemporaryDirectory(prefix="restore-proof-") as temp:
            yield Path(temp)
        return
    if _is_link(destination):
        raise ValueError("unsafe destination link")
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
    uri = database.resolve().as_uri() + "?mode=ro"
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
