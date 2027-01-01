"""I/J v33: discover 秘钥解析不得阻塞 loop、不得绕总时限。

此前 resolve_server_secrets（保险库阻塞读）在 gateway
loop 线程同步执行：探针慢秘钥 1.2s 让 loop 心跳停摆
1.31s，全部请求陪堵；且秘钥阶段在 v31 总时限之外，
0.2s 时限下仍 1.29s 成功返回，挂死保险库即无界等待。
修复：专用有界线程池隔离（满员 busy、槽位线程真结束
才释放），秘钥+connect+list 共用同一总时限。
"""
import asyncio
import sys
import threading
import time
import types

import pytest

import src.mcp_client.bridge as bridge
import src.mcp_client.store as store

CFG = {"name": "s1", "transport": "http",
       "url": "http://127.0.0.1:9/one", "enabled": True}


def _install_fake(monkeypatch, calls, secret):
    class FakeConfig:
        @classmethod
        def from_store_cfg(cls, cfg):
            return cfg

    class FakeAdapter:
        def __init__(self, servers):
            self.name = next(iter(servers))
            calls.append(f"adapter:{self.name}")

        async def connect_server(self, name):
            calls.append(name)
            return True

        async def list_tools(self, name):
            return {name: [types.SimpleNamespace(
                name="t1", description="d", inputSchema={})]}

        async def disconnect_all(self):
            calls.append(f"disconnect:{self.name}")

    fake = types.ModuleType("src.adapters.mcp.mcp_adapter")
    fake.MCPAdapter = FakeAdapter
    fake.MCPServerConfig = FakeConfig
    monkeypatch.setitem(
        sys.modules, "src.adapters.mcp.mcp_adapter", fake)
    monkeypatch.setattr(store, "resolve_server_secrets", secret)


def test_slow_secret_does_not_block_loop(monkeypatch):
    calls = []

    def slow_secret(cfg, **kw):
        time.sleep(0.6)
        return cfg

    _install_fake(monkeypatch, calls, slow_secret)
    monkeypatch.setattr(bridge, "_discover_timeout_s", lambda: 5.0)

    async def scenario():
        gaps = []
        last = time.monotonic()

        async def heartbeat():
            nonlocal last
            for _ in range(40):
                await asyncio.sleep(0.02)
                now = time.monotonic()
                gaps.append(now - last)
                last = now

        hb = asyncio.create_task(heartbeat())
        await asyncio.sleep(0.05)
        out = await bridge.discover_server(dict(CFG))
        await hb
        return out, gaps

    out, gaps = asyncio.run(scenario())
    assert [t["name"] for t in out] == ["t1"]
    assert max(gaps) < 0.3  # 修复前心跳停摆约秘钥全程
    assert bridge._DISCOVER_INFLIGHT == {}
    assert bridge._DISCOVER_SECRET_INFLIGHT == 0


def test_secret_phase_inside_total_budget(monkeypatch):
    calls = []
    gate = threading.Event()

    def hung_secret(cfg, **kw):
        gate.wait(5)
        return cfg

    _install_fake(monkeypatch, calls, hung_secret)
    monkeypatch.setattr(bridge, "_discover_timeout_s", lambda: 0.15)
    started = time.monotonic()
    with pytest.raises(RuntimeError, match="工具发现超时"):
        asyncio.run(bridge.discover_server(dict(CFG)))
    assert time.monotonic() - started < 0.6
    assert calls == []  # adapter 未建、外部 server 未碰
    assert bridge._DISCOVER_INFLIGHT == {}
    # 槽位只在线程真结束时释放：超时不提前放槽
    assert bridge._DISCOVER_SECRET_INFLIGHT == 1
    gate.set()
    deadline = time.monotonic() + 2
    while bridge._DISCOVER_SECRET_INFLIGHT and \
            time.monotonic() < deadline:
        time.sleep(0.01)
    assert bridge._DISCOVER_SECRET_INFLIGHT == 0


def test_secret_error_propagates_fail_closed(monkeypatch):
    calls = []

    def bad_secret(cfg, **kw):
        raise ValueError("vault ref missing")

    _install_fake(monkeypatch, calls, bad_secret)
    with pytest.raises(ValueError, match="vault ref missing"):
        asyncio.run(bridge.discover_server(dict(CFG)))
    assert calls == []
    assert bridge._DISCOVER_INFLIGHT == {}
    assert bridge._DISCOVER_SECRET_INFLIGHT == 0


def test_secret_pool_full_busy(monkeypatch):
    calls = []
    gate = threading.Event()
    entered = threading.Event()

    def gated_secret(cfg, **kw):
        entered.set()
        gate.wait(5)
        return cfg

    _install_fake(monkeypatch, calls, gated_secret)
    monkeypatch.setenv("JARVIS_MCP_MAX_BLOCKING_IN_FLIGHT", "1")
    monkeypatch.setattr(bridge, "_discover_timeout_s", lambda: 5.0)

    async def scenario():
        first = asyncio.create_task(
            bridge.discover_server(dict(CFG)))
        await asyncio.to_thread(entered.wait, 2)
        with pytest.raises(bridge.MCPServerBusyError,
                           match="秘钥解析在途已满"):
            await bridge.discover_server({**CFG, "name": "s2"})
        assert calls == []  # 两路都未碰外部 server
        gate.set()
        out = await first
        assert [t["name"] for t in out] == ["t1"]

    asyncio.run(scenario())
    assert bridge._DISCOVER_INFLIGHT == {}
    assert bridge._DISCOVER_SECRET_INFLIGHT == 0


def test_outer_cancel_during_secret(monkeypatch):
    calls = []
    gate = threading.Event()
    entered = threading.Event()

    def gated_secret(cfg, **kw):
        entered.set()
        gate.wait(5)
        return cfg

    _install_fake(monkeypatch, calls, gated_secret)
    monkeypatch.setattr(bridge, "_discover_timeout_s", lambda: 30.0)

    async def scenario():
        task = asyncio.create_task(
            bridge.discover_server(dict(CFG)))
        await asyncio.to_thread(entered.wait, 2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())
    assert calls == []
    assert bridge._DISCOVER_INFLIGHT == {}
    assert bridge._DISCOVER_SECRET_INFLIGHT == 1
    gate.set()
    deadline = time.monotonic() + 2
    while bridge._DISCOVER_SECRET_INFLIGHT and \
            time.monotonic() < deadline:
        time.sleep(0.01)
    assert bridge._DISCOVER_SECRET_INFLIGHT == 0
