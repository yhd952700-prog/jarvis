"""H1 电脑区：真画面帧 / per-bot 浏览器 / 终端明示 / 成果打开 /
接管阻断派工（真阻断 + 释放恢复）。

后端真接口测试（TestClient + 真 service/ops store），前端静态契约
与 G1 同口径（adapter 单接缝、页面零后端路径）。
"""
from __future__ import annotations

import pathlib

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
from _ui2_adapter import adapter_text as _adapter_text
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）

PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000a49444154789c6360000000020001e221bc33000000"
    "0049454e44ae426082")


class RealImageDesktopBackend:
    """真图后端替身：screenshot 回真 PNG 字节，显式 is_real_backend。"""

    is_real_backend = True

    def screenshot(self):
        return PNG_1PX

    def mouse_position(self):
        return (0, 0)

    def mouse_move(self, x, y):
        pass

    def mouse_click(self, x, y, button="left"):
        pass

    def mouse_scroll(self, dx, dy):
        pass

    def key_press(self, keys):
        pass

    def key_text(self, text):
        pass


def _client(tmp_path, backend_factory):
    from src.ai.desktop_control.service import DesktopSessionService
    from src.gateway.ai_management import GoalViewer
    from src.gateway.desktop_control import build_router

    from src.computer.lease import ComputerLeaseRegistry

    registry = ComputerLeaseRegistry(str(tmp_path / "leases.db"))
    registry.set_space_desktop_enabled("space-test", True,
                                       company_id="co-test")
    svc = DesktopSessionService(
        whitelist_check=lambda bot, tool: True,
        backend_factory=backend_factory,
        lock_root=tmp_path,
        computer_registry=registry,
    )
    owner = GoalViewer(principal="root", subtree=("root",), is_root=True)
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: owner, service=svc))
    return TestClient(app), svc


def test_desktop_screen_fake_backend_honest_409(tmp_path):
    from src.computer.backends.fake import FakeComputerBackend

    c, _ = _client(tmp_path, lambda: (FakeComputerBackend(), FakeComputerBackend()))
    sid = c.post("/v1/desktop-control/sessions",
                 json={"bot_key": "bot-1", "space_id": "space-test",
                       "company_id": "co-test"}).json()["session"]["session_id"]
    r = c.get(f"/v1/desktop-control/sessions/{sid}/screen")
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "screen_unavailable"
    assert "不显示假画面" in r.json()["detail"]["message"]
    # session_status 带 backend 真假标记
    sess = c.get(f"/v1/desktop-control/sessions/{sid}").json()["session"]
    assert sess["desktop_backend"] == "FakeComputerBackend"
    assert sess["desktop_backend_real"] is False
    assert sess["browser_backend_real"] is False


def test_desktop_screen_real_image_bytes(tmp_path):
    from src.computer.backends.fake import FakeComputerBackend

    c, _ = _client(tmp_path, lambda: (RealImageDesktopBackend(), FakeComputerBackend()))
    sid = c.post("/v1/desktop-control/sessions",
                 json={"bot_key": "bot-1", "space_id": "space-test",
                       "company_id": "co-test"}).json()["session"]["session_id"]
    r = c.get(f"/v1/desktop-control/sessions/{sid}/screen")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("image/png")
    assert r.content == PNG_1PX
    assert r.headers.get("x-jarvis-frame-sha256")


def test_bot_computer_summary_terminal_honest(tmp_path):
    from src.computer.backends.fake import FakeComputerBackend
    from src.ai.tools.browser_tools import close_all_bot_sessions

    close_all_bot_sessions()
    c, _ = _client(tmp_path, lambda: (FakeComputerBackend(), FakeComputerBackend()))
    c.post("/v1/desktop-control/sessions", json={"bot_key": "bot-9", "space_id": "space-test", "company_id": "co-test"})
    body = c.get("/v1/desktop-control/bots/bot-9/computer").json()
    assert body["bot_key"] == "bot-9"
    assert len(body["desktop_sessions"]) == 1
    assert body["browser"]["started"] is False
    assert body["browser"]["real"] is True
    assert body["terminal"]["connected"] is False
    assert "未接通" in body["terminal"]["reason"]
    # 别的 bot 看不到这台会话（per-bot 隔离）
    other = c.get("/v1/desktop-control/bots/bot-x/computer").json()
    assert other["desktop_sessions"] == []
    # 浏览器未启动时截图 409 明示，不回假图
    r = c.get("/v1/desktop-control/bots/bot-9/browser/screen")
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "browser_screen_unavailable"


def test_per_bot_browser_registry_isolated():
    from src.ai.tools.browser_tools import (
        bot_session_state, close_all_bot_sessions, close_bot_session,
        get_bot_session)

    close_all_bot_sessions()
    try:
        assert bot_session_state("bot-a")["started"] is False
        a = get_bot_session("bot-a")
        b = get_bot_session("bot-b")
        assert a is not b
        assert get_bot_session("bot-a") is a
        assert close_bot_session("bot-a") is True
        assert close_bot_session("bot-a") is False
        assert bot_session_state("bot-a")["started"] is False
    finally:
        close_all_bot_sessions()


@pytest.fixture()
def ops_store(tmp_path):
    from src.ai import ops_console as ops

    store = ops.OpsStateStore(tmp_path / "ops.json")
    ops.set_ops_store(store)
    yield store
    ops.set_ops_store(None)


def test_takeover_blocks_chat_dispatch_and_release_restores(ops_store):
    from src.ai import ops_console as ops
    from src.gateway.chat import ChatRequest, _enforce_takeover_dispatch_block

    req = ChatRequest(message="干活", session_id="workbench-bot-1")
    _enforce_takeover_dispatch_block(req)  # 未接管：放行
    ops.takeover_bot("bot-1", actor="owner", store=ops_store)
    with pytest.raises(HTTPException) as ei:
        _enforce_takeover_dispatch_block(req)
    assert ei.value.status_code == 423
    assert ei.value.detail["code"] == "bot_dispatch_blocked"
    assert ei.value.detail["taken_over"] is True
    # 别的 bot / 普通会话不受影响
    _enforce_takeover_dispatch_block(
        ChatRequest(message="x", session_id="workbench-bot-2"))
    _enforce_takeover_dispatch_block(
        ChatRequest(message="x", session_id="default"))
    ops.release_bot("bot-1", actor="owner", store=ops_store)
    _enforce_takeover_dispatch_block(req)  # 释放后恢复


def test_takeover_blocks_goal_dispatch_and_release_restores(ops_store):
    from src.ai import ops_console as ops
    from src.gateway.ai_management import AIStateManager, GoalWorkError

    mgr = object.__new__(AIStateManager)  # bypass SingletonMixin, fresh stub

    class Emp:
        name = "小明"

        def stable_id(self):
            return "bot-7"

    ops.takeover_bot("bot-7", actor="owner", store=ops_store)
    with pytest.raises(GoalWorkError) as ei:
        mgr._employee_takeover_gate(Emp(), pinned_agent="bot-7")
    assert ei.value.status_code == 423
    assert ei.value.code == "bot_dispatch_blocked"
    ops.release_bot("bot-7", actor="owner", store=ops_store)
    mgr._employee_takeover_gate(Emp(), pinned_agent="bot-7")  # 恢复


def test_adapter_h1_endpoints_exported():
    for path in (
        "/computer",
        "/browser/navigate",
        "/browser/close",
        "/browser/screen",
        "/screen",
        "/v1/files/download?path=",
        "/v1/files/content?path=",
    ):
        assert path in ADAPTER, path
    for name in (
        "computerSummary", "desktopOpen", "desktopScreen",
        "browserNavigate", "browserClose", "browserScreen",
        "readFileContent", "downloadFile",
    ):
        assert f"{name}: {name}" in ADAPTER, name
    # Duplicate download channel deleted (fe3): downloadFile is single.
    assert "artifactDownloadUrl" not in ADAPTER
    # fe25 单权威：无 Space 门的旧桌面通道整删，不得回潮
    for gone in ("startDesktopSession", "desktopScreenUrl",
                 "browserScreenUrl"):
        assert gone not in ADAPTER, gone


def test_frontend_computer_and_results_wiring():
    # 段界定到 botconsole 本 script:其后 B/C 组尾段脚本含推送 SW
    # 注册 URL(/v1/push/sw.js,单接缝唯一例外),不属本段
    g1 = INDEX.split('id="botconsole-g1-js"', 1)[1].split('</script>', 1)[0]
    # Computer surface is the computer island (batch2B); results are
    # the files island (fe3). Old string markers must stay deleted.
    for marker in (
        "renderFilesIsland", "readFileContent", "downloadFile",
        "派工已真阻断",
    ):
        assert marker in g1, marker
    assert "不放假画面" in INDEX  # ci55 honest marker moved out of g1
    for gone in ("art-view", "art-dl", "resultsHTML", "browser-open"):
        assert gone not in g1, gone
    # 页面零后端路径字符串（adapter 单接缝口径不变）
    assert "/v1/" not in g1 and "/api/v2/" not in g1
