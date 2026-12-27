"""upgrade-check-c guard 20261227: manager config/entry/read shapes fail-closed."""
import json
import math

import pytest

from src.upgrade.manager import UpgradeConfig, UpgradeManager
from src.upgrade.models import Phase


def cfg(tmp_path, **kw):
    root = tmp_path / "app"
    root.mkdir(exist_ok=True)
    kw.setdefault("app_root", root)
    return UpgradeConfig(**kw)


def manager(tmp_path, **kw):
    return UpgradeManager(cfg(tmp_path, **kw))


def test_config_flags_only_true(tmp_path):
    c = cfg(tmp_path, allow_same_or_downgrade="false",
            allow_data_downgrade=1)
    assert c.allow_same_or_downgrade is False
    assert c.allow_data_downgrade is False
    assert cfg(tmp_path, allow_same_or_downgrade=True).allow_same_or_downgrade is True


def test_config_sequences_bare_string_is_one(tmp_path):
    c = cfg(tmp_path, install_roots="src", protected_paths=".env",
            extra_state_files="x.db")
    assert c.install_roots == ("src",)
    assert ".env" in c.protected_paths and "." not in c.protected_paths
    assert c.extra_state_files == ("x.db",)
    for kw in (dict(install_roots=[{"token": "s"}]),
               dict(protected_paths=[None]),
               dict(extra_state_files=123),
               dict(install_roots=[])):
        with pytest.raises(ValueError):
            cfg(tmp_path, **kw)


def test_config_byte_caps_and_paths_judged(tmp_path):
    for kw in (dict(max_artifact_bytes=math.nan),
               dict(max_artifact_bytes=-5),
               dict(max_uncompressed_bytes="1024"),
               dict(max_uncompressed_bytes=True),
               dict(max_artifact_bytes=10**30),
               dict(app_root={"token": "s"}),
               dict(data_dir={"token": "s"}),
               dict(backup_root=["x"]),
               dict(state_dir=123),
               dict(public_key={"token": "s"}),
               dict(source={"token": "s"}),
               dict(self_check={"token": "s"})):
        with pytest.raises(ValueError):
            cfg(tmp_path, **kw)


def test_status_and_last_check_tampered_rows_cleaned(tmp_path):
    m = manager(tmp_path)
    m.status_path.write_text(json.dumps(["x"]), encoding="utf-8")
    assert m.status()["phase"] == "unknown"
    m._set_status(Phase.COMPLETED, "ok")
    assert m.status()["phase"] == "completed"
    m.status_path.write_text(json.dumps({
        "phase": {"token": "s"}, "message": ["m"], "backup_id": {"x": 1},
        "detail": {"token": "sekret", "pruned": 2}, "extra": "ride",
    }), encoding="utf-8")
    st = m.status()
    assert "sekret" not in json.dumps(st) and "extra" not in st
    assert st["detail"] == {"pruned": 2}
    m.check_state_path.write_text(json.dumps("hello"), encoding="utf-8")
    assert m.last_check() == {"status": "unreadable",
                              "message": "上次检查记录无法读取"}
    out = m.annotate_last_check(notified="false", notify_results="abc",
                                next_check_at={"token": "s"},
                                job_id={"token": "s"})
    assert out["notified"] is False and out["notify_results"] == []
    assert "sekret" not in json.dumps(out) and "token" not in json.dumps(out)


def test_annotate_notify_rows_cleaned(tmp_path):
    m = manager(tmp_path)
    out = m.annotate_last_check(
        notified=True,
        notify_results=[{"ok": "false", "channel": ["x"], "detail": {"a": 1}},
                        {"ok": True, "channel": "tray", "detail": "ok"}],
        next_check_at="2026-12-28T00:00:00+00:00", job_id="job-1")
    assert out["notified"] is True
    assert [r["ok"] for r in out["notify_results"]] == [False, True]
    assert out["job_id"] == "job-1"


def test_backup_migration_tampered_not_riding(tmp_path):
    m = manager(tmp_path)
    (m.config.state_dir / "backup-migration.json").write_text(json.dumps({
        "schema": "evil", "moved": "banana", "token": "sekret",
        "from": {"x": 1}}), encoding="utf-8")
    assert m.backup_migration() is None
    (m.config.state_dir / "backup-migration.json").write_text(json.dumps({
        "schema": "jarvis.backup-migration/1", "from": "/old", "to": "/new",
        "moved": 2, "skipped": "x", "at": "2026-12-27", "token": "sekret",
    }), encoding="utf-8")
    rec = m.backup_migration()
    assert rec["moved"] == 2 and rec["skipped"] == 0
    assert "sekret" not in json.dumps(rec)
    assert "sekret" not in json.dumps(m.backup_summary())


def test_check_trigger_and_source_flags_judged(tmp_path):
    class Load:
        ok = "false"
        reason = {"token": "sekret"}
        manifest = ["x"]
        offline = "false"

    class Source:
        description = {"token": "sekret"}
        is_remote = "false"
        manifest_sha256 = {"token": "sekret"}

        def load_manifest(self):
            return Load()

    root = tmp_path / "app"
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "src" / "version.py").write_text(
        'APP_VERSION = "2.0.0"\n', encoding="utf-8")
    m = manager(tmp_path, source=Source())
    result = m.check(trigger={"token": "sekret"})
    assert result.status.value == "unreachable"
    assert result.offline is False
    assert "sekret" not in json.dumps(m.last_check())
    assert m._check_trigger == "manual"
