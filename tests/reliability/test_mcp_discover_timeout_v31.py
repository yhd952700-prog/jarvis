"""I/J v31: discover connect+list 必须有总时限。

此前 connect/list 裸 await：配置 timeout 上限 600s 且
connect 内 init 与 tools/list 各吃一份，gateway discover
请求可挂十几分钟（探针 connect/list 挂死均不返回）。
总时限默认 60s、env 可调钳 [1,300]，超时人话报错，
finally 有界断开照跑，外层取消不折成超时。
"""
import asyncio
import sys
import time
import types

import pytest

import src.mcp_client.bridge as bridge
import src.mcp_client.store as store

CFG = {"name": "s1", "transport": "http",
       "url": "http://127.0.0.1:9/one", "enabled": True,
       "timeout": 600}


def _install_fake(monkeypatch, mode, calls):
    class FakeConfig:
        @classmethod
        def from_store_cfg(cls, cfg):
            return cfg

    class FakeAdapter:
        def __init__(self, servers):
            self.cfg = next(iter(servers.values()))

        async def connect_server(self, name):
            calls.append("connect")
            if mode == "connect_hang":
                await asyncio.sleep(3600)
            return mode != "connect_fail"

        def get_connection_error(self, name):
            return types.SimpleNamespace(detail="boom-connect")

        async def list_tools(self, name):
            calls.append("list")
            if mode == "list_hang":
                await asyncio.sleep(3600)
            return {name: [types.SimpleNamespace(
                name="t1", description="d", inputSchema={})]}

        async def disconnect_all(self):
            calls.append("disconnect")

    fake = types.ModuleType("src.adapters.mcp.mcp_adapter")
    fake.MCPAdapter = FakeAdapter
    fake.MCPServerConfig = FakeConfig
    monkeypatch.setitem(
        sys.modules, "src.adapters.mcp.mcp_adapter", fake)
    monkeypatch.setattr(
        store, "resolve_server_secrets", lambda cfg, **kw: cfg)
    monkeypatch.setattr(bridge, "_discover_timeout_s", lambda: 0.2)


def test_hung_connect_times_out_and_disconnects(monkeypatch):
    calls = []
    _install_fake(monkeypatch, "connect_hang", calls)
    start = time.monotonic()
    with pytest.raises(RuntimeError, match="工具发现超时"):
        asyncio.run(bridge.discover_server(dict(CFG)))
    assert time.monotonic() - start < 2.0
    assert calls == ["connect", "disconnect"]


def test_hung_list_times_out_and_disconnects(monkeypatch):
    calls = []
    _install_fake(monkeypatch, "list_hang", calls)
    start = time.monotonic()
    with pytest.raises(RuntimeError, match="工具发现超时"):
        asyncio.run(bridge.discover_server(dict(CFG)))
    assert time.monotonic() - start < 2.0
    assert calls == ["connect", "list", "disconnect"]


def test_normal_discover_unaffected(monkeypatch):
    calls = []
    _install_fake(monkeypatch, "ok", calls)
    out = asyncio.run(bridge.discover_server(dict(CFG)))
    assert [t["name"] for t in out] == ["t1"]
    assert calls == ["connect", "list", "disconnect"]


def test_connect_failure_not_masked_as_timeout(monkeypatch):
    calls = []
    _install_fake(monkeypatch, "connect_fail", calls)
    with pytest.raises(RuntimeError, match="boom-connect"):
        asyncio.run(bridge.discover_server(dict(CFG)))
    assert calls == ["connect", "disconnect"]


def test_outer_cancellation_not_folded_into_timeout(monkeypatch):
    calls = []
    _install_fake(monkeypatch, "connect_hang", calls)
    monkeypatch.setattr(bridge, "_discover_timeout_s", lambda: 30.0)

    async def scenario():
        task = asyncio.create_task(
            bridge.discover_server(dict(CFG)))
        await asyncio.sleep(0.05)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert task.cancelled()

    asyncio.run(scenario())
    assert calls == ["connect", "disconnect"]


def test_timeout_env_clamped_and_invalid_falls_back(monkeypatch):
    monkeypatch.delenv("JARVIS_MCP_DISCOVER_TIMEOUT_S",
                       raising=False)
    assert bridge._discover_timeout_s() == 60.0
    monkeypatch.setenv("JARVIS_MCP_DISCOVER_TIMEOUT_S", "99999")
    assert bridge._discover_timeout_s() == 300.0
    monkeypatch.setenv("JARVIS_MCP_DISCOVER_TIMEOUT_S", "0")
    assert bridge._discover_timeout_s() == 1.0
    monkeypatch.setenv("JARVIS_MCP_DISCOVER_TIMEOUT_S", "junk")
    assert bridge._discover_timeout_s() == 60.0
    monkeypatch.setenv("JARVIS_MCP_DISCOVER_TIMEOUT_S", "nan")
    assert bridge._discover_timeout_s() == 60.0
    monkeypatch.setenv("JARVIS_MCP_DISCOVER_TIMEOUT_S", "45")
    assert bridge._discover_timeout_s() == 45.0
