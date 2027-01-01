"""I/J v32: discover 并发必须有界准入。

此前并发无界：探针同 server 20 路、不同 server 30 路
全准入，每路新起 stdio 子进程/http 会话最长占满总
时限，同 server 重复发现还竞写发现缓存。同 server
只许 1 路、全局上限 env 可调钳 [1,64]，满员 fail-fast
busy 不碰外部 server，释放走 finally 不漏槽。
"""
import asyncio
import sys
import types

import pytest

import src.mcp_client.bridge as bridge
import src.mcp_client.store as store

CFG = {"name": "s1", "transport": "http",
       "url": "http://127.0.0.1:9/one", "enabled": True}


def _install_fake(monkeypatch, calls, gate=None, mode="ok"):
    class FakeConfig:
        @classmethod
        def from_store_cfg(cls, cfg):
            return cfg

    class FakeAdapter:
        def __init__(self, servers):
            self.name = next(iter(servers))

        async def connect_server(self, name):
            calls.append(name)
            if gate is not None:
                await gate.wait()
            if mode == "hang":
                await asyncio.sleep(3600)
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
    monkeypatch.setattr(
        store, "resolve_server_secrets", lambda cfg, **kw: cfg)


def test_same_server_second_discover_busy(monkeypatch):
    calls = []

    async def scenario():
        gate = asyncio.Event()
        _install_fake(monkeypatch, calls, gate=gate)
        first = asyncio.create_task(
            bridge.discover_server(dict(CFG)))
        await asyncio.sleep(0.05)
        with pytest.raises(bridge.MCPServerBusyError,
                           match="已在进行中"):
            await bridge.discover_server(dict(CFG))
        assert calls == ["s1"]  # 第二路未碰外部 server
        gate.set()
        out = await first
        assert [t["name"] for t in out] == ["t1"]
        # 释放后同 server 可再发现，不漏槽
        out = await bridge.discover_server(dict(CFG))
        assert [t["name"] for t in out] == ["t1"]

    asyncio.run(scenario())
    assert bridge._DISCOVER_INFLIGHT == {}


def test_global_cap_busy_and_other_server_parallel(monkeypatch):
    calls = []
    monkeypatch.setenv("JARVIS_MCP_MAX_DISCOVER_IN_FLIGHT", "2")

    async def scenario():
        gate = asyncio.Event()
        _install_fake(monkeypatch, calls, gate=gate)
        tasks = [asyncio.create_task(bridge.discover_server(
            {**CFG, "name": f"s{i}"})) for i in (1, 2)]
        await asyncio.sleep(0.05)
        with pytest.raises(bridge.MCPServerBusyError,
                           match="在途已满"):
            await bridge.discover_server({**CFG, "name": "s3"})
        assert sorted(calls) == ["s1", "s2"]
        gate.set()
        outs = await asyncio.gather(*tasks)
        assert all([t["name"] for t in o] == ["t1"] for o in outs)

    asyncio.run(scenario())
    assert bridge._DISCOVER_INFLIGHT == {}


def test_slot_released_on_timeout_and_cancel(monkeypatch):
    calls = []
    _install_fake(monkeypatch, calls, mode="hang")
    monkeypatch.setattr(bridge, "_discover_timeout_s", lambda: 0.1)
    with pytest.raises(RuntimeError, match="工具发现超时"):
        asyncio.run(bridge.discover_server(dict(CFG)))
    assert bridge._DISCOVER_INFLIGHT == {}

    async def scenario():
        monkeypatch.setattr(
            bridge, "_discover_timeout_s", lambda: 30.0)
        task = asyncio.create_task(
            bridge.discover_server(dict(CFG)))
        await asyncio.sleep(0.05)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())
    assert bridge._DISCOVER_INFLIGHT == {}


def test_cap_env_clamped_and_invalid_falls_back(monkeypatch):
    monkeypatch.delenv("JARVIS_MCP_MAX_DISCOVER_IN_FLIGHT",
                       raising=False)
    assert bridge._max_discover_in_flight() == 8
    monkeypatch.setenv("JARVIS_MCP_MAX_DISCOVER_IN_FLIGHT", "999")
    assert bridge._max_discover_in_flight() == 64
    monkeypatch.setenv("JARVIS_MCP_MAX_DISCOVER_IN_FLIGHT", "0")
    assert bridge._max_discover_in_flight() == 1
    monkeypatch.setenv("JARVIS_MCP_MAX_DISCOVER_IN_FLIGHT", "junk")
    assert bridge._max_discover_in_flight() == 8


def test_busy_is_retryable(monkeypatch):
    assert bridge.MCPServerBusyError.retryable is True
    calls = []

    async def scenario():
        gate = asyncio.Event()
        _install_fake(monkeypatch, calls, gate=gate)
        first = asyncio.create_task(
            bridge.discover_server(dict(CFG)))
        await asyncio.sleep(0.05)
        with pytest.raises(bridge.MCPServerBusyError) as caught:
            await bridge.discover_server(dict(CFG))
        assert caught.value.retryable is True
        gate.set()
        await first

    asyncio.run(scenario())
