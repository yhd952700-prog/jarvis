"""补丁清零分片1 console 退役守卫（2026-12-21）。

步1 落定方案 + 旧入口观察计数全路径 + 回滚 env 移除：
- JARVIS_DEFAULT_ENTRY=console 不再回滚根入口（env 已移除，只记
  rollback_env_configured 供核销残留部署，绝不生效）；
- 观察读数含调用次数（分面+总计）、客户端版本分桶、内部/外部
  引用、最后调用（时刻/面/方法/路径/版本）；
- 离线未知不算零：旧包缺席或观察窗不足时 deletion_gate 不 ready，
  双归零不冒充可删。
十查未全过不硬删旧树；本片真删回滚面与已无消费方的 env 引用。
"""
from __future__ import annotations

import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _bundles(tmp_path: Path):
    console_dir = tmp_path / "console"
    console_dir.mkdir()
    (console_dir / "index.html").write_text(
        "<html>legacy</html>", encoding="utf-8")
    (console_dir / "legacy-only.js").write_text("x", encoding="utf-8")
    ui2_dir = tmp_path / "ui2-workbench"
    ui2_dir.mkdir()
    (ui2_dir / "index.html").write_text(
        "<html><head></head>ui2</html>", encoding="utf-8")
    return console_dir, ui2_dir


def _app(tmp_path: Path):
    pytest.importorskip("fastapi")
    from fastapi import FastAPI

    from src.gateway.console_static import mount_console

    console_dir, ui2_dir = _bundles(tmp_path)
    app = FastAPI()
    mount_console(app, dist=console_dir, ui2_dir=ui2_dir)
    return app


def test_rollback_env_no_longer_rolls_back_root(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from src.gateway.console_static import (
        legacy_console_observation,
        resolve_default_entry,
    )

    monkeypatch.setenv("JARVIS_DEFAULT_ENTRY", "console")
    assert resolve_default_entry() == "ui2"
    app = _app(tmp_path)
    with TestClient(app) as client:
        root = client.get("/")
        assert root.status_code == 200
        assert "ui2" in root.text
        assert "legacy" not in root.text
    observation = legacy_console_observation(app)
    assert observation["configured_entry"] == "ui2"
    assert observation["default_entry"] == "ui2"
    # 残留部署仍可见（核销面），但绝不生效。
    assert observation["rollback_env_configured"] is True


def test_observation_full_path_counts_versions_internal_last(
    tmp_path, monkeypatch
):
    from fastapi.testclient import TestClient

    from src.gateway.console_static import legacy_console_observation

    monkeypatch.delenv("JARVIS_DEFAULT_ENTRY", raising=False)
    app = _app(tmp_path)
    with TestClient(app) as client:
        # 内部引用（testclient 回环）+ 显式客户端版本。
        assert client.get(
            "/console/",
            headers={"x-jarvis-client-version": "1.9.0"},
        ).status_code == 200
        # 根回落旧资产同样进全路径计数。
        assert client.get(
            "/legacy-only.js",
            headers={"user-agent": "Jarvis/2.0.2 (desktop)"},
        ).status_code == 200
    with TestClient(app, client=("203.0.113.9", 1234)) as external:
        assert external.post(
            "/console/legacy-write",
            headers={"referer": "https://example.invalid/page"},
        ).status_code == 404
    observation = legacy_console_observation(app)
    assert observation["prefix_hits"] == 2
    assert observation["root_fallback_hits"] == 1
    assert observation["total_hits"] == 3
    assert observation["internal_hits"] == 2
    assert observation["external_hits"] == 1
    assert observation["client_versions"] == {
        "1.9.0": 1, "2.0.2": 1, "unknown": 1}
    assert observation["last_hit_surface"] == "prefix"
    assert observation["last_hit_method"] == "POST"
    assert observation["last_hit_path"] == "/console/legacy-write"
    assert observation["last_client_version"] == "unknown"
    assert isinstance(observation["last_hit_at"], float)
    assert observation["last_hit_at"] >= observation["observation_started_at"]
    gate = observation["deletion_gate"]
    assert gate["ready"] is False
    assert gate["status"] == "blocked_hits"


def test_offline_unknown_is_not_zero(tmp_path, monkeypatch):
    """旧包缺席时双归零是离线未知，不是可删证据。"""
    from fastapi import FastAPI

    from src.gateway.console_static import (
        legacy_console_observation,
        mount_console,
    )

    monkeypatch.delenv("JARVIS_DEFAULT_ENTRY", raising=False)
    _console_dir, ui2_dir = _bundles(tmp_path)
    app = FastAPI()
    mount_console(app, dist=tmp_path / "missing", ui2_dir=ui2_dir)
    observation = legacy_console_observation(app)
    assert observation["total_hits"] == 0
    assert observation["legacy_bundle_present"] is False
    assert observation["offline_unknown"] is True
    gate = observation["deletion_gate"]
    assert gate["ready"] is False
    assert gate["status"] == "unknown_offline"


def test_deletion_gate_requires_full_window_zero_hits(
    tmp_path, monkeypatch
):
    from src.gateway.console_static import (
        LEGACY_OBSERVATION_MIN_WINDOW_S,
        legacy_console_observation,
    )

    monkeypatch.delenv("JARVIS_DEFAULT_ENTRY", raising=False)
    # B5 分片C 收紧：ready 须持久账本证据（内存零命中重启即遗忘），
    # 本例以账本文件落观察窗，满窗判定口径不变。
    monkeypatch.setenv(
        "JARVIS_LEGACY_CONSOLE_OBSERVATION_FILE",
        str(tmp_path / "legacy-observation.json"))
    app = _app(tmp_path)
    # 窗口不足：零命中也不 ready。
    gate = legacy_console_observation(app)["deletion_gate"]
    assert gate["ready"] is False
    assert gate["status"] == "blocked_window"
    # 满窗 + 旧包在位 + 双归零 + 持久账本才 ready。
    app.state.legacy_console_observation_started_at = (
        time.time() - LEGACY_OBSERVATION_MIN_WINDOW_S - 1)
    from src.gateway.console_static import _save_observation_ledger

    _save_observation_ledger(app)
    observation = legacy_console_observation(app)
    assert observation["offline_unknown"] is False
    assert observation["deletion_gate"]["ready"] is True
    assert observation["deletion_gate"]["status"] == "ready"


def test_rollback_env_references_deleted_from_launch_surfaces():
    for rel in (
        "src/desktop/service.py",
        "scripts/smoke_release_ui.py",
        "scripts/ops/audit_console_readability.py",
    ):
        text = (ROOT / rel).read_text(encoding="utf-8", errors="ignore")
        assert "JARVIS_DEFAULT_ENTRY" not in text, rel
