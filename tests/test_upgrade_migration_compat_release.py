"""Line-B upgrade system: migration registry gate, compat matrix, release
record (semver / 12 acceptance / eight pieces), real backup-restore drill."""
from __future__ import annotations

import hashlib
import importlib.util
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str):
    try:
        return __import__(f"src.upgrade.{name}", fromlist=[name])
    except Exception:
        spec = importlib.util.spec_from_file_location(
            name, ROOT / "src" / "upgrade" / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod


mr = _load("migration_registry")
cm = _load("compat_matrix")
rr = _load("release_record")


def test_registry_valid_and_covers_four_kinds():
    index = mr.registry_index()
    assert {e.kind for e in index.values()} == set(mr.MigrationKind)


def test_destructive_requires_authorization():
    with pytest.raises(mr.MigrationGateError):
        mr.authorize_migration("credential-dpapi-wrap")
    assert mr.authorize_migration(
        "credential-dpapi-wrap", authorization="Hughes 2026-12-18").destructive


def test_unregistered_and_wipe_and_no_forward_fix_refused():
    with pytest.raises(mr.MigrationGateError):
        mr.authorize_migration("nope")
    with pytest.raises(mr.MigrationGateError):
        mr.MigrationEntry("x", mr.MigrationKind.SCHEMA, "1", "2", "s",
                          wipe_rebuild=True).validate()
    with pytest.raises(mr.MigrationGateError):
        mr.MigrationEntry("y", mr.MigrationKind.SCHEMA, "1", "2", "s",
                          reversible=False).validate()


def test_pre_upgrade_requirements_include_backup_verify_drill():
    steps = " ".join(mr.pre_upgrade_requirements("alembic-001-008"))
    assert "auto-backup" in steps and "verify backup" in steps and "drill" in steps


def test_compat_matrix_complete_and_renders():
    cm.validate_matrix()
    table = cm.render_markdown()
    for surface in cm.CompatSurface:
        assert surface.value in table
    with pytest.raises(ValueError):
        cm.validate_matrix(cm.MATRIX[:-1])


def test_semver_bump_rules():
    assert rr.bump_kind("2.0.0", "2.0.1") == "PATCH"
    assert rr.bump_kind("2.0.1", "2.1.0") == "MINOR"
    assert rr.bump_kind("2.1.0", "3.0.0") == "MAJOR"
    for bad in [("2.0.0", "2.0.0"), ("2.0.0", "2.0.2"), ("2.0.0", "2.1.1"),
                ("2.0.0", "v2.0.1")]:
        with pytest.raises(rr.ReleaseRecordError):
            rr.bump_kind(*bad)


def _record(**over):
    base = dict(version="2.0.1", commit="8050146f", changes=["fix"],
                dependencies="uv.lock", schema="alembic 007 / data-schema v2",
                api="openapi unchanged", compatibility="matrix 2026-12-18",
                build_time="2026-12-18T07:36:00-08:00", sha256="a" * 64,
                tests="pytest green",
                acceptance_12={i: True for i in rr.PRE_RELEASE_ACCEPTANCE_12},
                eight_pieces={p: True for p in rr.RELEASE_EIGHT_PIECES})
    base.update(over)
    return rr.ReleaseRecord(**base)


def test_release_record_gate():
    assert len(rr.PRE_RELEASE_ACCEPTANCE_12) == 12
    assert len(rr.RELEASE_EIGHT_PIECES) == 8
    _record().validate()
    with pytest.raises(rr.ReleaseRecordError):
        _record(acceptance_12={}).validate()
    with pytest.raises(rr.ReleaseRecordError):
        _record(eight_pieces={}).validate()
    with pytest.raises(rr.ReleaseRecordError):
        _record(sha256="xyz").validate()
    # 2.0.0 is explicitly not a trusted baseline until re-accepted
    assert _record(version="2.0.0").baseline_trusted is False


def test_real_backup_verify_corrupt_restore_drill(tmp_path):
    """真演练: seed data dir -> backup_data -> verify -> corrupt -> restore
    -> byte-identical + sqlite integrity. Uses the real backups module."""
    backups = _load("backups")
    app_root, data_dir = tmp_path / "app", tmp_path / "data"
    data_dir.mkdir(parents=True)
    app_root.mkdir()
    db = data_dir / "jarvis.sqlite3"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE bots (id TEXT, name TEXT)")
    con.execute("INSERT INTO bots VALUES ('b1', 'Jarvis')")
    con.commit(); con.close()
    (data_dir / "settings.json").write_text('{"lang": "zh"}', encoding="utf-8")
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in (db, data_dir / "settings.json")}

    (app_root / "src").mkdir()
    (app_root / "src" / "version.py").write_text('APP_VERSION = "2.0.0"\n')
    dest = tmp_path / "backup"
    backups.backup_code(app_root, ["src"], dest)
    backups.backup_data(app_root, data_dir, [], dest)
    backups.verify_backup(dest)

    db.write_bytes(b"corrupted")
    (data_dir / "settings.json").write_text("{}", encoding="utf-8")
    backups.restore_data(app_root, data_dir, dest)

    # settings.json restores byte-for-byte; the SQLite file is a VACUUM INTO
    # snapshot, so its bytes legitimately differ -- logical equality below.
    after = hashlib.sha256((data_dir / "settings.json").read_bytes()).hexdigest()
    assert after == before["settings.json"]
    con = sqlite3.connect(db)
    assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert con.execute("SELECT name FROM bots").fetchone()[0] == "Jarvis"
    con.close()
