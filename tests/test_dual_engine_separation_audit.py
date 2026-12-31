"""Dual-engine separation audit core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.separation_audit as contract

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_layouts_through_ts_core(ts_core, tmp_path):
    from src.upgrade.separation import audit_program_data_separation

    app = tmp_path / "Jarvis"
    data = tmp_path / "JarvisData"
    separated = audit_program_data_separation(app_root=app, data_dir=data)
    assert separated["ok"] is True
    assert separated["layout"] == "separated"
    assert separated["issues"] == []

    portable = audit_program_data_separation(
        app_root=app, data_dir=app / "data",
        protected_paths=("data", "data/**"))
    assert portable["ok"] is True
    assert portable["layout"] == "portable"

    unprotected = audit_program_data_separation(
        app_root=app, data_dir=app / "data")
    assert unprotected["ok"] is False
    assert unprotected["layout"] == "invalid"
    assert unprotected["issues"]

    same = audit_program_data_separation(app_root=app, data_dir=app)
    assert same["ok"] is False
    assert same["layout"] == "invalid"

    app_inside = audit_program_data_separation(
        app_root=data / "Jarvis", data_dir=data)
    assert app_inside["ok"] is False
    assert app_inside["layout"] == "invalid"


def test_state_backup_checks_through_ts_core(ts_core, tmp_path):
    from src.upgrade.separation import audit_program_data_separation

    app = tmp_path / "Jarvis"
    result = audit_program_data_separation(
        app_root=app, data_dir=tmp_path / "JarvisData",
        state_dir=app / "state", backup_root=app / "backups",
        protected_paths=("backups", "backups/**"))
    assert result["layout"] == "separated"
    assert result["ok"] is False
    assert [c["name"] for c in result["checks"]] == [
        "data_dir", "state_dir", "backup_root"]
    assert [c["ok"] for c in result["checks"]] == [True, False, True]


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    import src.dual_engine.separation_audit as contract
    from src.dual_engine.computer import SidecarUnavailableError
    from src.upgrade.separation import audit_program_data_separation

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    result = audit_program_data_separation(
        app_root=tmp_path / "Jarvis", data_dir=tmp_path / "JarvisData")
    assert result["ok"] is False
    assert result["layout"] == "invalid"
    assert result["issues"]
