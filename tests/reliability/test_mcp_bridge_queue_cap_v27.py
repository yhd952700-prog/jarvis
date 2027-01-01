"""I/J v27: MCP bridge 同名 server 串行队列有界准入。

此前同名 server 调用在 asyncio.Lock 上无界排队（实测 50 个
同名调用全排队零拒绝），每名等待者占一条调用线程最长等满
timeout，且授权新鲜复核在排队前完成，排队越久撤销失效窗口
越大。现 1 运行 + N 排队（JARVIS_MCP_MAX_QUEUED_PER_SERVER
默认 16），满员 fail-fast busy；busy 工具确定未执行，网关
写路径列入 pause_exceptions 释放 claim 不烧批准单。
"""
import asyncio
import sys
import threading
import time
import types
from pathlib import Path

import pytest

from src.mcp_client.bridge import (
    MCPServerBusyError,
    _LoopRunner,
    _max_queued_per_server,
)

CFG = {"name": "s1", "transport": "http",
       "url": "http://127.0.0.1:9/one", "enabled": True}


def _install_fake(monkeypatch, release, started):
    class FakeConfig:
        @classmethod
        def from_store_cfg(cls, cfg):
            return cfg

    class FakeAdapter:
        def __init__(self, servers):
            pass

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


def _spawn(runner, cfg, tool, box, key, timeout=30):
    def call():
        try:
            box[key] = runner.run(
                lambda: runner._call(cfg, tool, {}), timeout=timeout)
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


def test_full_queue_fails_fast_and_queued_still_run(monkeypatch):
    monkeypatch.setenv("JARVIS_MCP_MAX_QUEUED_PER_SERVER", "2")
    release, started = threading.Event(), []
    _install_fake(monkeypatch, release, started)
    runner, box = _LoopRunner(), {}
    threads = [_spawn(runner, CFG, "slow", box, "slow")]
    _wait_started(started, ("s1", "slow"))
    threads += [_spawn(runner, CFG, "fast", box, f"q{i}")
                for i in range(2)]
    time.sleep(0.3)
    begin = time.time()
    with pytest.raises(MCPServerBusyError):
        runner.run(lambda: runner._call(CFG, "fast", {}), timeout=30)
    assert time.time() - begin < 2, "满员必须快速拒绝而非排队等满 timeout"
    assert started == [("s1", "slow")], "busy 调用不得碰 adapter"
    release.set()
    for thread in threads:
        thread.join(timeout=10)
    assert box == {"slow": "ok", "q0": "ok", "q1": "ok"}
    assert runner._server_inflight == {}, "完成计数须归零不漏槽"
    assert runner.run(lambda: runner._call(CFG, "fast", {}),
                      timeout=10) == "ok"


def test_other_server_not_blocked_by_full_queue(monkeypatch):
    monkeypatch.setenv("JARVIS_MCP_MAX_QUEUED_PER_SERVER", "0")
    release, started = threading.Event(), []
    _install_fake(monkeypatch, release, started)
    runner, box = _LoopRunner(), {}
    slow = _spawn(runner, CFG, "slow", box, "slow")
    _wait_started(started, ("s1", "slow"))
    with pytest.raises(MCPServerBusyError):
        runner.run(lambda: runner._call(CFG, "fast", {}), timeout=30)
    other = dict(CFG, name="s2")
    assert runner.run(lambda: runner._call(other, "fast", {}),
                      timeout=10) == "ok", "不同 server 仍并行"
    release.set()
    slow.join(timeout=10)
    assert box == {"slow": "ok"}


def test_queued_timeout_frees_slot(monkeypatch):
    monkeypatch.setenv("JARVIS_MCP_MAX_QUEUED_PER_SERVER", "1")
    release, started = threading.Event(), []
    _install_fake(monkeypatch, release, started)
    runner, box = _LoopRunner(), {}
    slow = _spawn(runner, CFG, "slow", box, "slow")
    _wait_started(started, ("s1", "slow"))
    queued = _spawn(runner, CFG, "fast", box, "queued", timeout=0.3)
    queued.join(timeout=10)
    assert isinstance(box["queued"], TimeoutError)
    time.sleep(0.2)
    admitted = _spawn(runner, CFG, "fast", box, "admitted")
    time.sleep(0.3)
    assert "admitted" not in box, "超时等待者须释放槽位给新调用排队"
    release.set()
    slow.join(timeout=10)
    admitted.join(timeout=10)
    assert box["slow"] == box["admitted"] == "ok"
    assert runner._server_inflight == {}


def test_cap_env_clamped(monkeypatch):
    for raw, expected in [("", 16), ("abc", 16), ("-5", 0),
                          ("99999", 256), ("3", 3)]:
        monkeypatch.setenv("JARVIS_MCP_MAX_QUEUED_PER_SERVER", raw)
        assert _max_queued_per_server() == expected, raw


def test_gateway_write_busy_releases_claim_guard():
    text = Path("src/gateway/mcp.py").read_text(encoding="utf-8")
    assert "pause_exceptions=(MCPVaultError," in text
    assert "MCPServerBusyError))" in text
    assert '"code": "mcp_server_busy"' in text
