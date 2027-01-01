"""I/J v28: MCP bridge 排队期间授权撤销窗口消除。

v27 有界队列后，授权新鲜复核仍在排队前完成：调用排队等待
期间 server 被停用/删除/撤销分配，轮到它时仍按旧授权执行，
撤销失效窗口 = 排队时长。现 authorize 回调在拿到串行锁、
真正执行前于 loop 内复核，撤销即拒且不碰 adapter；网关写
路径把 MCPRevokedError 列入 pause_exceptions，工具确定未
执行、批准单不烧，重新授权后同一写单可恢复。
"""
import asyncio
import sys
import threading
import time
import types
from pathlib import Path

import pytest

from src.mcp_client.bridge import MCPRevokedError, _LoopRunner

CFG = {"name": "s1", "transport": "http",
       "url": "http://127.0.0.1:9/one", "enabled": True}


def _install_fake(monkeypatch, release, started, seen_cfgs):
    class FakeConfig:
        @classmethod
        def from_store_cfg(cls, cfg):
            return cfg

    class FakeAdapter:
        def __init__(self, servers):
            seen_cfgs.append(dict(next(iter(servers.values()))))

        async def disconnect_all(self):
            pass

        async def call_tool(self, name, tool, arguments, **kw):
            started.append((name, tool))
            if tool == "slow":
                while not release.is_set():
                    await asyncio.sleep(0.01)
            return types.SimpleNamespace(
                content=[types.SimpleNamespace(text="ok")],
                is_error=False, structured_content=None)

    fake = types.ModuleType("src.adapters.mcp.mcp_adapter")
    fake.MCPAdapter = FakeAdapter
    fake.MCPServerConfig = FakeConfig
    monkeypatch.setitem(sys.modules, "src.adapters.mcp.mcp_adapter", fake)


def _spawn(runner, tool, box, key, authorize=None):
    def call():
        try:
            box[key] = runner.run(
                lambda: runner._call(CFG, tool, {}, authorize=authorize),
                timeout=30)
        except BaseException as exc:  # noqa: BLE001 - 记录给断言
            box[key] = exc
    thread = threading.Thread(target=call)
    thread.start()
    return thread


def _wait_started(started, item):
    deadline = time.time() + 5
    while item not in started and time.time() < deadline:
        time.sleep(0.01)
    assert item in started


def test_revoked_while_queued_never_reaches_adapter(monkeypatch):
    release, started, seen = threading.Event(), [], []
    _install_fake(monkeypatch, release, started, seen)
    runner, box = _LoopRunner(), {}
    authorized = {"ok": True}

    def authorize():
        if not authorized["ok"]:
            raise PermissionError("已停用，拒绝调用（撤销即失效）。")
        return CFG

    slow = _spawn(runner, "slow", box, "slow", authorize)
    _wait_started(started, ("s1", "slow"))
    queued = _spawn(runner, "fast", box, "queued", authorize)
    time.sleep(0.3)  # queued 已准入排队，授权此时被撤销
    authorized["ok"] = False
    release.set()
    slow.join(timeout=10)
    queued.join(timeout=10)
    assert box["slow"] == "ok"
    assert isinstance(box["queued"], MCPRevokedError), box["queued"]
    assert isinstance(box["queued"], PermissionError)
    assert started == [("s1", "slow")], "撤销后排队调用不得碰 adapter"
    assert runner._server_inflight == {}, "拒绝后计数归零不漏槽"
    # 重新授权后同一调用可恢复执行
    authorized["ok"] = True
    assert runner.run(
        lambda: runner._call(CFG, "fast", {}, authorize=authorize),
        timeout=10) == "ok"


def test_authorize_fresh_cfg_is_what_executes(monkeypatch):
    release, started, seen = threading.Event(), [], []
    _install_fake(monkeypatch, release, started, seen)
    runner = _LoopRunner()
    fresh = dict(CFG, url="http://127.0.0.1:9/two")
    assert runner.run(
        lambda: runner._call(CFG, "fast", {},
                             authorize=lambda: fresh),
        timeout=10) == "ok"
    assert seen[-1]["url"] == "http://127.0.0.1:9/two", \
        "执行须用锁内复核返回的新鲜配置，非排队前快照"


def test_authorize_wrong_server_refused(monkeypatch):
    release, started, seen = threading.Event(), [], []
    _install_fake(monkeypatch, release, started, seen)
    runner = _LoopRunner()
    with pytest.raises(MCPRevokedError):
        runner.run(
            lambda: runner._call(
                CFG, "fast", {},
                authorize=lambda: dict(CFG, name="other")),
            timeout=10)
    assert started == []


def test_gateway_write_revoked_releases_claim_guard():
    text = Path("src/gateway/mcp.py").read_text(encoding="utf-8")
    assert "MCPRevokedError" in text
    assert "pause_exceptions=(MCPVaultError," in text
    assert '"code": "mcp_revoked"' in text
    bridge = Path("src/mcp_client/bridge.py").read_text(encoding="utf-8")
    assert "authorize=lambda" in bridge or "authorize=_authorize" in bridge
