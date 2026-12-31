"""restore-check-b guard 20261226: CLI/trash/project restore shapes."""
from __future__ import annotations

import json

import pytest


def test_restore_value_sources_size_path_id():
    from src.common.restore_value import (
        judged_entry_path, judged_entry_size, judged_restore_id,
        judged_sources,
    )

    assert judged_sources("config") == ["config"]
    assert judged_sources(["config", "config", "memory"]) == ["config", "memory"]
    assert judged_sources({"config": 1}) is None
    assert judged_sources([{"token": "x"}]) is None
    assert judged_sources([123]) is None
    assert judged_sources(None) is None
    assert judged_entry_size(12) == 12
    assert judged_entry_size(None) == 0
    assert judged_entry_size(-1) is None
    assert judged_entry_size("12") is None
    assert judged_entry_size(True) is None
    assert judged_entry_size(float("nan")) is None
    assert judged_entry_path("/x/a.txt") == "/x/a.txt"
    assert judged_entry_path({"token": "x"}) is None
    assert judged_entry_path("") is None
    assert judged_restore_id("abc-1") == "abc-1"
    assert judged_restore_id({"a": 1}) is None
    assert judged_restore_id("a b") is None
    assert judged_restore_id("") is None


def _cmd():
    from src.cli.backup_commands import BackupCommandManager

    cmd = object.__new__(BackupCommandManager)
    cmd._source_paths = {}
    return cmd


def test_plan_restore_garbage_shapes_fail_closed():
    cmd = _cmd()
    # exists="false" must not plan a restore
    data = {"config": {"exists": "false", "type": "file",
                       "path": "/x/a.txt", "size_bytes": 1}}
    plan, skipped = cmd._plan_restore(data, ["config"], "/tmp/rt-x")
    assert plan == [] and skipped == ["config"]
    # files not a dict: no crash, nothing planned
    data = {"config": {"exists": True, "type": "directory",
                       "path": "/x", "files": ["a.txt"]}}
    plan, _ = cmd._plan_restore(data, ["config"], "/tmp/rt-x")
    assert plan == []
    # garbage / negative size: entry skipped, no fake bytes
    for size in ({"n": 1}, -50, "12", float("inf")):
        data = {"config": {"exists": True, "type": "file",
                           "path": "/x/a.txt", "size_bytes": size}}
        plan, _ = cmd._plan_restore(data, ["config"], "/tmp/rt-x")
        assert plan == [], size
    # container selected entry: no crash, no repr echo
    plan, skipped = cmd._plan_restore({}, [{"token": "SECRET"}], None)
    assert plan == [] and "SECRET" not in repr(skipped)
    # container entry path in-place: no repr path planned
    data = {"unknownsrc": {"exists": True, "type": "file",
                           "path": {"token": "SECRET"}, "size_bytes": 1}}
    plan, _ = cmd._plan_restore(data, ["unknownsrc"], None)
    assert plan == []
    # deleted="false" is not a tombstone (only true True)
    data = {"config": {"exists": True, "type": "file", "path": "/x/a.txt",
                       "size_bytes": 1, "deleted": "false"}}
    plan, _ = cmd._plan_restore(data, ["config"], "/tmp/rt-x")
    assert len(plan) == 1
    data["config"]["deleted"] = True
    plan, _ = cmd._plan_restore(data, ["config"], "/tmp/rt-x")
    assert plan == []


def test_restore_backup_entry_garbage_refused():
    cmd = _cmd()
    with pytest.raises(ValueError):
        cmd.restore_backup({"token": "SECRET"})
    with pytest.raises(ValueError):
        cmd.restore_backup("abc", sources={"config": 1})
    with pytest.raises(ValueError):
        cmd.restore_backup("abc", target={"token": "SECRET"})
    with pytest.raises(ValueError):
        cmd.restore_backup("../etc")


def test_trash_record_container_fields_cleaned(tmp_path, monkeypatch):
    from src.gateway import files as gf

    root = tmp_path / "trash"
    (root / "abc123").mkdir(parents=True)
    record = {
        "backup_id": {"token": "SECRET"},
        "approval_id": ["x"],
        "account": {"token": "SECRET"},
        "space_id": {"token": "SECRET"},
        "area": "private",
        "path": {"token": "SECRET"},
        "kind": "file",
        "deleted_by": 123,
        "deleted_at": float("inf"),
        "stored_name": {"token": "SECRET"},
    }
    (root / "abc123" / "backup.json").write_text(
        json.dumps(record), encoding="utf-8")
    monkeypatch.setattr(gf, "_trash_root", lambda: str(root))
    cleaned = gf._read_trash_record("abc123")
    assert cleaned is not None
    assert "SECRET" not in repr(cleaned)
    assert cleaned["account"] == ""
    assert cleaned["path"] == ""
    assert cleaned["deleted_at"] is None


def test_project_restore_unhashable_id_no_crash():
    import threading

    from src.gateway.projects import ProjectStore

    store = object.__new__(ProjectStore)
    store._projects = {"p1": {"project_id": "p1", "archived_at": 1.0}}
    store._inner_lock = threading.RLock()
    assert store.get({"a": 1}) is None
    assert store.exists(["p1"]) is False
    assert store.restore({"a": 1}) == (False, False)
    assert store.archive(["p1"]) == (False, False)
    assert store.delete({"a": 1}) == (False, False)
