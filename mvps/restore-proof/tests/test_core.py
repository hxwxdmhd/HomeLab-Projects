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

def test_zip_limits_and_portable_paths(tmp_path: Path) -> None:
    for index, name in enumerate(("..\\escape.txt", "C:/escape.txt", "a:stream", "CON.txt", "a/../x")):
        archive = tmp_path / f"bad-{index}.zip"
        with zipfile.ZipFile(archive, "w") as bundle:
            bundle.writestr(name, "bad")
        dest = tmp_path / f"out-{index}"
        try:
            safe_extract_zip(archive, dest)
        except ValueError:
            assert not dest.exists()
        else:
            raise AssertionError(f"unsafe path accepted: {name}")
    archive = tmp_path / "large.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("a", "1234")
        bundle.writestr("b", "1234")
    for limits in ({"max_members": 1}, {"max_member_bytes": 3}, {"max_total_bytes": 7}):
        try:
            safe_extract_zip(archive, tmp_path / "limited", **limits)
        except ValueError:
            assert not (tmp_path / "limited").exists()
        else:
            raise AssertionError("ZIP limit ignored")


def test_zip_duplicate_casefold(tmp_path: Path) -> None:
    archive = tmp_path / "duplicate.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("a.txt", "one")
        bundle.writestr("A.txt", "two")
    try:
        safe_extract_zip(archive, tmp_path / "out")
    except ValueError:
        assert not (tmp_path / "out").exists()
    else:
        raise AssertionError("duplicate path accepted")


def test_manifest_rejects_internal_symlink(tmp_path: Path) -> None:
    target = tmp_path / "real.txt"
    target.write_text("data", encoding="utf-8")
    manifest = create_manifest(tmp_path)
    try:
        (tmp_path / "alias.txt").symlink_to(target)
    except OSError:
        # Windows hosts may not have symlink creation privileges.
        import unittest
        raise unittest.SkipTest("symlink creation unavailable")
    manifest["files"][0]["path"] = "alias.txt"
    try:
        verify_files(tmp_path, manifest)
    except ValueError:
        pass
    else:
        raise AssertionError("internal symlink accepted")


def test_manifest_creation_rejects_unverifiable_paths(tmp_path: Path) -> None:
    import unittest
    for name in ("CON.txt", "trailing.", "a:stream", "back\\slash"):
        root = tmp_path / name.replace("\\", "_").replace(":", "_")
        root.mkdir()
        try:
            (root / name).write_text("synthetic", encoding="utf-8")
        except OSError:
            continue  # Native Windows already rejects these filenames.
        with unittest.TestCase().assertRaises(ValueError):
            create_manifest(root)
    root = tmp_path / "case-collision"
    root.mkdir()
    (root / "a.txt").write_text("one", encoding="utf-8")
    (root / "A.txt").write_text("two", encoding="utf-8")
    if len(list(root.iterdir())) == 2:
        with unittest.TestCase().assertRaises(ValueError):
            create_manifest(root)
