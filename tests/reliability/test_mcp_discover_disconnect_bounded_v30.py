"""I/J v30: discover_server 的 finally 断开必须有界。

v29 只给缓存会话淘汰/指纹切换的 disconnect 加了上限，
discover_server 的 finally 仍裸 await disconnect_all()：
实测工具已列出、断开挂死时 discover 永不返回（探针 2s
仍挂）；断开抛错还会掩盖成功结果或原始连接错误。
gateway 外部调用 finally 同类，一并走共享有界断开。
"""
import asyncio
import sys
import time
import types

import pytest

import src.mcp_client.bridge as bridge
import src.mcp_client.store as store

CFG = {"name": "s1", "transport": "http",
       "url": "http://127.0.0.1:9/one", "enabled": True}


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
            return mode != "connect_fail"

        def get_connection_error(self, name):
            return types.SimpleNamespace(detail="boom-connect")

        async def list_tools(self, name):
            calls.append("list")
            return {name: [types.SimpleNamespace(
                name="t1", description="d", inputSchema={})]}

        async def disconnect_all(self):
            calls.append("disconnect")
            if mode == "hang":
                await asyncio.sleep(3600)
            if mode in ("raise", "connect_fail"):
                raise RuntimeError("boom-disconnect")

    fake = types.ModuleType("src.adapters.mcp.mcp_adapter")
    fake.MCPAdapter = FakeAdapter
    fake.MCPServerConfig = FakeConfig
    monkeypatch.setitem(
        sys.modules, "src.adapters.mcp.mcp_adapter", fake)
    monkeypatch.setattr(
        store, "resolve_server_secrets", lambda cfg, **kw: cfg)
    monkeypatch.setattr(bridge, "_DISCONNECT_TIMEOUT_S", 0.2)


def test_hung_disconnect_does_not_block_discovered_tools(monkeypatch):
    calls = []
    _install_fake(monkeypatch, "hang", calls)
    start = time.monotonic()
    out = asyncio.run(bridge.discover_server(dict(CFG)))
    elapsed = time.monotonic() - start
    assert [t["name"] for t in out] == ["t1"]
    assert elapsed < 2.0
    assert calls == ["connect", "list", "disconnect"]


def test_raising_disconnect_does_not_mask_success(monkeypatch):
    calls = []
    _install_fake(monkeypatch, "raise", calls)
    out = asyncio.run(bridge.discover_server(dict(CFG)))
    assert [t["name"] for t in out] == ["t1"]
    assert calls[-1] == "disconnect"


def test_raising_disconnect_does_not_mask_connect_error(monkeypatch):
    calls = []
    _install_fake(monkeypatch, "connect_fail", calls)
    with pytest.raises(RuntimeError, match="boom-connect"):
        asyncio.run(bridge.discover_server(dict(CFG)))
    assert calls == ["connect", "disconnect"]


def test_normal_disconnect_still_runs(monkeypatch):
    calls = []
    _install_fake(monkeypatch, "ok", calls)
    out = asyncio.run(bridge.discover_server(dict(CFG)))
    assert [t["name"] for t in out] == ["t1"]
    assert calls == ["connect", "list", "disconnect"]


def test_outer_cancellation_not_swallowed(monkeypatch):
    monkeypatch.setattr(bridge, "_DISCONNECT_TIMEOUT_S", 30.0)

    class HungAdapter:
        async def disconnect_all(self):
            await asyncio.sleep(3600)

    async def scenario():
        task = asyncio.create_task(
            bridge.disconnect_adapter_bounded(HungAdapter()))
        await asyncio.sleep(0.05)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert task.cancelled()

    asyncio.run(scenario())
