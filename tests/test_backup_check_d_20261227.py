"""backup-check-d: upgrade backup verify/restore/create shapes fail-closed."""
import hashlib
import json
import os
from pathlib import Path

import pytest

from src.upgrade import backups as B
from src.upgrade.errors import BackupCorrupt, RollbackError, SnapshotError


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _mk(root, entries, code_manifest=None, data_manifest=None):
    bd = root / "backup"
    (bd / "data").mkdir(parents=True)
    (bd / "code.zip").write_bytes(b"zipbytes")
    cm = code_manifest if code_manifest is not None else {
        "schema": "jarvis.code-backup/1", "sha256": _sha(bd / "code.zip"),
        "roots": ["src"],
    }
    (bd / "code-backup.json").write_text(
        cm if isinstance(cm, str) else json.dumps(cm))
    dm = data_manifest if data_manifest is not None else {
        "schema": "jarvis.data-backup/1", "entries": entries}
    (bd / "data-backup.json").write_text(
        dm if isinstance(dm, str) else json.dumps(dm))
    return bd


def _entry(root, rel="x.txt", content="hi", **kw):
    bd = _mk(root, [])
    (bd / "data" / rel).parent.mkdir(parents=True, exist_ok=True)
    (bd / "data" / rel).write_text(content)
    e = {"kind": "data", "relpath": rel,
         "sha256": _sha(bd / "data" / rel), "sqlite": False}
    e.update(kw)
    dm = {"schema": "jarvis.data-backup/1", "entries": [e]}
    (bd / "data-backup.json").write_text(json.dumps(dm))
    return bd


def test_verify_empty_or_garbage_sha_never_passes(tmp_path):
    bd = _entry(tmp_path / "a", sha256="")
    with pytest.raises(BackupCorrupt):
        B.verify_backup(bd)
    bd = _entry(tmp_path / "b")
    cm = {"schema": "jarvis.code-backup/1", "sha256": "", "roots": ["src"]}
    (bd / "code-backup.json").write_text(json.dumps(cm))
    with pytest.raises(BackupCorrupt):
        B.verify_backup(bd)
    # duplicate entries rejected, tampered file rejected
    bd = _entry(tmp_path / "c")
    dm = json.loads((bd / "data-backup.json").read_text())
    dm["entries"] = dm["entries"] * 2
    (bd / "data-backup.json").write_text(json.dumps(dm))
    with pytest.raises(BackupCorrupt):
        B.verify_backup(bd)


def test_verify_garbage_manifest_shapes_no_crash_no_echo(tmp_path):
    for i, cm in enumerate([[], "x", 3, "null"]):
        bd = _mk(tmp_path / f"a{i}", [], code_manifest=cm)
        with pytest.raises(BackupCorrupt):
            B.verify_backup(bd)
    for i, ent in enumerate(["x.txt", ["x"], [{"kind": {"api_key": "SECRET"},
                                              "relpath": "x.txt"}],
                             [{"kind": "data",
                               "relpath": {"api_key": "SECRET"}}],
                             [{"kind": "data", "relpath": "x.txt",
                               "sha256": {"api_key": "SECRET"}}]]):
        bd = _mk(tmp_path / f"b{i}", ent)
        with pytest.raises(BackupCorrupt) as ei:
            B.verify_backup(bd)
        assert "SECRET" not in str(ei.value)
    for v in [None, {"api_key": "SECRET"}, 123, "", "   "]:
        with pytest.raises((BackupCorrupt, RollbackError)) as ei:
            B.verify_backup(v)
        assert "SECRET" not in str(ei.value)


def test_restore_symlink_escape_and_false_sqlite(tmp_path):
    app, data = tmp_path / "app", tmp_path / "data"
    app.mkdir(); data.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("OUTSIDE")
    bd = _mk(tmp_path / "r", [{"kind": "data", "relpath": "evil.txt",
                               "sha256": _sha(outside), "sqlite": "false"}])
    os.symlink(outside, bd / "data" / "evil.txt")
    with pytest.raises(RollbackError):
        B.restore_data(app, data, bd)
    assert not (data / "evil.txt").exists()
    # sqlite="false" is not sqlite: plain file restores as plain file
    bd = _entry(tmp_path / "s", sqlite="false")
    assert B.restore_data(app, data, bd) == 1
    assert (data / "x.txt").read_text() == "hi"


def test_duplicate_key_manifest_cannot_flip_preconditions(tmp_path):
    data = tmp_path / "data"; data.mkdir()
    bd = tmp_path / "backup"; (bd / "data").mkdir(parents=True)
    (bd / "data-backup.json").write_text(
        '{"schema":"jarvis.data-backup/1","secrets_excluded":true,'
        '"secrets_excluded":false,"master_key_present":true,"entries":[]}')
    with pytest.raises(RollbackError):
        B.assert_restore_preconditions(data, bd)
    # duplicate keys in verify manifests rejected too
    bd2 = _entry(tmp_path / "v")
    (bd2 / "data-backup.json").write_text(
        '{"schema":"jarvis.data-backup/1","schema":"jarvis.data-backup/1",'
        '"entries":[]}')
    with pytest.raises(BackupCorrupt):
        B.verify_backup(bd2)


def test_backup_code_bare_roots_and_zip_symlink(tmp_path):
    app = tmp_path / "app"
    (app / "src").mkdir(parents=True)
    (app / "src" / "f.py").write_text("x=1")
    dest = tmp_path / "dest"; dest.mkdir()
    victim = tmp_path / "victim.zip"; victim.write_text("VICTIM")
    os.symlink(victim, dest / "code.zip")
    r = B.backup_code(app, "src", dest)  # bare str = one root
    assert r.file_count == 1
    assert victim.read_text() == "VICTIM"
    assert not (dest / "code.zip").is_symlink()
    for roots in [[{"api_key": "SECRET"}], [123], [], None, [""]]:
        with pytest.raises(RollbackError) as ei:
            B.backup_code(app, roots, tmp_path / "dest2")
        assert "SECRET" not in str(ei.value)


def test_backup_data_garbage_shapes(tmp_path):
    app, data = tmp_path / "app", tmp_path / "data"
    app.mkdir(); data.mkdir()
    (data / "x.txt").write_text("hi")
    # bare-string extra_files is one file, never char-split
    extra = app / "config.json"; extra.write_text("{}")
    r = B.backup_data(app, data, str(extra), tmp_path / "out")
    assert r.file_count == 2
    for args in [({"api_key": "SECRET"}, data, [], tmp_path / "o1"),
                 (app, None, [], tmp_path / "o2"),
                 (app, data, [], ""),
                 (app, data, [{"api_key": "SECRET"}], tmp_path / "o3"),
                 (app, data, [], tmp_path / "o4", [{"api_key": "SECRET"}])]:
        with pytest.raises((RollbackError, SnapshotError)) as ei:
            B.backup_data(*args)
        assert "SECRET" not in str(ei.value)
