import json
import sqlite3
import zipfile
from pathlib import Path

from restore_proof.core import create_manifest, safe_extract_zip, verify_files, verify_sqlite, verify_zip


def test_file_manifest_round_trip(tmp_path: Path) -> None:
    root = tmp_path / "data"
    root.mkdir()
    (root / "a.txt").write_text("alpha", encoding="utf-8")
    manifest = create_manifest(root)
    report = verify_files(root, manifest)
    assert report["status"] == "PASS"
    (root / "a.txt").write_text("tampered", encoding="utf-8")
    assert verify_files(root, manifest)["status"] == "FAIL"


def test_zip_restore_and_traversal_rejection(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "a.txt").write_text("alpha", encoding="utf-8")
    manifest = create_manifest(source)
    archive = tmp_path / "good.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.write(source / "a.txt", "a.txt")
    assert verify_zip(archive, manifest)["status"] == "PASS"
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w") as bundle:
        bundle.writestr("../escape.txt", "bad")
    try:
        safe_extract_zip(bad, tmp_path / "restore")
    except ValueError as exc:
        assert "unsafe" in str(exc)
    else:
        raise AssertionError("path traversal was accepted")


def test_sqlite_integrity_and_table_assertion(tmp_path: Path) -> None:
    database = tmp_path / "db.sqlite"
    connection = sqlite3.connect(database)
    connection.execute("CREATE TABLE events(id INTEGER PRIMARY KEY, value TEXT)")
    connection.commit()
    connection.close()
    assert verify_sqlite(database, ["events"])["status"] == "PASS"
    assert verify_sqlite(database, ["missing"])["status"] == "FAIL"


def test_manifest_rejects_escape(tmp_path: Path) -> None:
    manifest = {"files": [{"path": "../x", "size": 1, "sha256": "x"}]}
    try:
        verify_files(tmp_path, manifest)
    except ValueError as exc:
        assert "escapes" in str(exc)
    else:
        raise AssertionError("escaping manifest path was accepted")
