"""startup-check 20261227 守卫：启动残留面垃圾形状 fail-closed。

范围：LifecycleManager.startup/ready + 启动临时清扫
（temp_sweep）。已覆盖面（桌面启动门/profile//v1/startup、
boot autostart、plugin auto-start）不重做。
"""
from __future__ import annotations

import os

import pytest

from src.common import temp_sweep
from src.core.lifecycle import LifecycleManager


def _manager(application):
    manager = LifecycleManager.__new__(LifecycleManager)
    manager.application = application
    return manager


def test_lifecycle_garbage_application_never_started():
    for garbage in ({"x": 1}, "false", ["x"], None, 1, True):
        result = _manager(garbage).startup()
        assert result["status"] != "started", garbage
        assert "SECRET" not in repr(result)
    assert _manager({"x": 1}).ready()["status"] != "ready"


def test_lifecycle_fake_health_ready_sanitized():
    class Fake:
        def health(self):
            return {"status": "ok", "token": "SECRET", "nested": {"password": "SECRET"}}

        def ready(self):
            return "false"

    result = _manager(Fake()).startup()
    assert "SECRET" not in repr(result)
    assert result["ready"] != "false"
    assert result["status"] != "started"


def test_lifecycle_health_exception_type_only():
    class Boom:
        def health(self):
            raise RuntimeError("SECRET-detail")

        def ready(self):
            return {"status": "ready"}

    result = _manager(Boom()).startup()
    assert result["status"] != "started"
    assert "SECRET" not in repr(result)


def _fresh_artifact(tmp_path):
    target = tmp_path / "jarvis-selfcheck-999999-abc"
    target.mkdir()
    return target


@pytest.mark.parametrize("kwargs", [
    {"age_limit": float("nan")},
    {"age_limit": float("inf")},
    {"age_limit": -999999},
    {"age_limit": {"a": 1}},
    {"age_limit": "0"},
    {"age_limit": True},
    {"now": float("inf")},
    {"now": float("nan")},
    {"now": {"a": 1}},
    {"now": "9999999999"},
])
def test_sweep_garbage_age_or_now_keeps_fresh(tmp_path, monkeypatch, kwargs):
    monkeypatch.setattr(temp_sweep, "pid_is_alive", lambda pid: False)
    target = _fresh_artifact(tmp_path)
    stats = temp_sweep.sweep_stale_temp_artifacts(
        directory=str(tmp_path), **kwargs)
    assert target.exists(), kwargs
    assert stats["removed"] == 0


def test_sweep_garbage_directory_and_limit_no_crash(tmp_path, monkeypatch):
    monkeypatch.setattr(temp_sweep, "pid_is_alive", lambda pid: False)
    for directory in ({"a": 1}, ["x"], 123, True):
        stats = temp_sweep.sweep_stale_temp_artifacts(directory=directory)
        assert stats == {"matched": 0, "removed": 0, "kept": 0}
    target = _fresh_artifact(tmp_path)
    for limit in ({"a": 1}, float("nan"), "2", True, -5, 10**18):
        stats = temp_sweep.sweep_stale_temp_artifacts(
            directory=str(tmp_path), max_candidates=limit)
        assert target.exists()
        assert stats["matched"] <= 64


def test_evidence_sandbox_garbage_age_keeps_secrets(tmp_path):
    root = tmp_path / temp_sweep.EVIDENCE_DIR_NAME
    (root / "data").mkdir(parents=True)
    (root / "data" / "master.key").write_text("x", encoding="utf-8")
    (root / "auth_secrets.json").write_text("{}", encoding="utf-8")
    for kwargs in ({"age_limit": float("nan")}, {"age_limit": -1},
                   {"now": float("inf")}, {"age_limit": {"a": 1}}):
        stats = temp_sweep.sweep_stale_evidence_sandboxes(
            directory=str(tmp_path), **kwargs)
        assert root.exists(), kwargs
        assert stats["removed"] == 0


def test_run_sweep_tampered_flag_still_runs_once(monkeypatch):
    calls = {"count": 0}

    def fake_sweep():
        calls["count"] += 1
        return {"matched": 1, "removed": 0, "kept": 1}

    monkeypatch.setattr(temp_sweep, "sweep_stale_temp_artifacts", fake_sweep)
    monkeypatch.setattr(temp_sweep, "_swept", "false")
    assert temp_sweep.run_startup_temp_sweep()["matched"] == 1
    assert temp_sweep.run_startup_temp_sweep()["matched"] == 0
    assert calls["count"] == 1
    assert os.path.exists(__file__)
