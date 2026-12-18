"""2026-12-18 P0：冷启动直达 2.0 工作台、无登录页、旧网关不复用。

覆盖：启动页文案不再承诺登录页；启动门对旧版（版本/入口不符）报 stale
且不进门；桌面子进程环境钉死 ui2 入口、忽略陈旧回滚开关；ui2 缺失时
拒绝启动而不是回落旧 console 登录页；健康身份校验认版本+入口。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from src.desktop import app as desktop_app
from src.desktop import startup
from src.desktop.native_window import splash_page
from src.desktop.service import GatewayService
from src.version import APP_VERSION


def test_splash_promises_workbench_not_login() -> None:
    page = splash_page()
    assert "正在启动贾维斯" in page
    assert "自动进入工作台" in page
    assert "登录页" not in page


def _probe_with(monkeypatch: pytest.MonkeyPatch, body: dict[str, Any]) -> dict[str, Any]:
    monkeypatch.setattr(
        startup,
        "http_json",
        lambda url, timeout=2.0: {"ok": True, "status": 200, "body": body, "error": None},
    )
    return startup.probe_startup("http://127.0.0.1:8080")


def test_gate_ready_only_for_current_ui2_gateway(monkeypatch: pytest.MonkeyPatch) -> None:
    ok = _probe_with(
        monkeypatch,
        {"state": "ready", "version": APP_VERSION, "default_entry": "ui2"},
    )
    assert ok["state"] == "ready"
    for body in (
        {"state": "ready", "version": "1.0.0", "default_entry": "ui2"},
        {"state": "ready", "version": APP_VERSION, "default_entry": "console"},
        {"state": "ready"},
    ):
        assert _probe_with(monkeypatch, body)["state"] == "stale"


def test_gate_stale_does_not_enter_and_explains(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        startup,
        "probe_startup",
        lambda base_url, timeout=2.0: {
            "reachable": True,
            "state": "stale",
            "body": {"state": "ready", "version": "1.0.0"},
            "error": None,
            "legacy": False,
        },
    )
    result = startup.wait_until_ready(
        "http://127.0.0.1:8080", timeout=5.0, sleep=lambda _s: None
    )
    assert result["state"] == "stale"
    assert result["console_ok"] is False
    assert "旧版" in result["detail"]
    assert "登录页" in result["detail"]


def test_gateway_env_pins_ui2_and_ignores_console_rollback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "ui2-workbench").mkdir()
    (tmp_path / "ui2-workbench" / "index.html").write_text("<html></html>", encoding="utf-8")
    monkeypatch.setenv("JARVIS_DEFAULT_ENTRY", "console")
    monkeypatch.setenv("JARVIS_UI2_DIR", "/nonexistent/stale")
    env = GatewayService(root=tmp_path)._gateway_env()
    assert "JARVIS_DEFAULT_ENTRY" not in env
    assert env["JARVIS_UI2_DIR"] == str(tmp_path / "ui2-workbench")


def test_missing_ui2_refuses_start_instead_of_login_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("JARVIS_UI2_DIR", raising=False)
    service = GatewayService(root=tmp_path)
    assert service.start() is False
    assert service.last_error is not None
    assert "工作台" in service.last_error
    assert "重新安装" in service.last_error


def test_service_healthy_requires_current_ui2(monkeypatch: pytest.MonkeyPatch) -> None:
    bodies = iter(
        [
            {"service": "jarvis-gateway", "version": APP_VERSION, "default_entry": "ui2"},
            {"service": "jarvis-gateway", "version": "1.0.0", "default_entry": "ui2"},
            {"service": "jarvis-gateway", "version": APP_VERSION},
            {"service": "other", "version": APP_VERSION, "default_entry": "ui2"},
        ]
    )
    monkeypatch.setattr(
        desktop_app,
        "http_json",
        lambda url, timeout=2.0: {
            "ok": True,
            "status": 200,
            "body": next(bodies),
            "error": None,
        },
    )
    healthy = desktop_app.DesktopApp._service_healthy
    assert healthy("http://127.0.0.1:8080/") is True
    assert healthy("http://127.0.0.1:8080/") is False
    assert healthy("http://127.0.0.1:8080/") is False
    assert healthy("http://127.0.0.1:8080/") is False
