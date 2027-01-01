"""I/J v35: 网关 async 端点 store 读不得阻塞 loop。

v33/v34 隔离了秘钥解析，但 gateway async 端点
mcp_server_discover/mcp_server_call 仍同步调
store.get_server/load_discovered（64MB 上限文件读+JSON
解析）与 save_discovered 写锁：探针慢读 1.2s 让 loop
心跳停摆 1.22s，挂死磁盘/锁无界。修复：bridge 公开
get_server_async/load_discovered_async/save_discovered_
async（与秘钥同一有界线程池+10s 时限+满员 busy+槽位
线程真结束才释放），网关 async 面改走它们，busy/超时
503 retryable、坏配置 422。同步 def 端点（线程池）与
_exec 执行线程内 _authorize 复核不在 loop 上，不动。
"""
import asyncio
import json
import pathlib
import threading
import time

import pytest

import src.mcp_client.bridge as bridge
import src.mcp_client.store as store


def _drain():
    deadline = time.monotonic() + 2
    while bridge._DISCOVER_SECRET_INFLIGHT and \
            time.monotonic() < deadline:
        time.sleep(0.01)
    assert bridge._DISCOVER_SECRET_INFLIGHT == 0


def test_slow_store_read_does_not_block_loop(monkeypatch):
    def slow_get(name, path=None):
        time.sleep(0.6)
        return {"name": name, "enabled": True}

    monkeypatch.setattr(store, "get_server", slow_get)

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
        out = await bridge.get_server_async("s1", timeout_s=5.0)
        await hb
        return out, gaps

    out, gaps = asyncio.run(scenario())
    assert out == {"name": "s1", "enabled": True}
    assert max(gaps) < 0.3
    _drain()


def test_store_read_timeout_bounded_slot_held(monkeypatch):
    gate = threading.Event()

    def hung_get(name, path=None):
        gate.wait(5)
        return None

    monkeypatch.setattr(store, "get_server", hung_get)
    started = time.monotonic()
    with pytest.raises(TimeoutError):
        asyncio.run(bridge.get_server_async("s1", timeout_s=0.15))
    assert time.monotonic() - started < 0.6
    assert bridge._DISCOVER_SECRET_INFLIGHT == 1
    gate.set()
    _drain()


def test_store_error_and_invalid_timeout(monkeypatch):
    def bad_get(name, path=None):
        raise store.MCPConfigError("配置文件读不懂")

    monkeypatch.setattr(store, "get_server", bad_get)
    with pytest.raises(store.MCPConfigError, match="读不懂"):
        asyncio.run(bridge.get_server_async("s1", timeout_s=5.0))
    _drain()
    for bad in (0, -1, float("nan"), float("inf"), "5", True):
        with pytest.raises(ValueError, match="有限正秒数"):
            asyncio.run(bridge.get_server_async("s1", timeout_s=bad))
        with pytest.raises(ValueError, match="有限正秒数"):
            asyncio.run(bridge.load_discovered_async(timeout_s=bad))
    _drain()


def test_store_pool_full_busy(monkeypatch):
    gate = threading.Event()
    entered = threading.Event()

    def gated_get(name, path=None):
        entered.set()
        gate.wait(5)
        return {"name": name}

    monkeypatch.setattr(store, "get_server", gated_get)
    monkeypatch.setenv("JARVIS_MCP_MAX_BLOCKING_IN_FLIGHT", "1")

    async def scenario():
        first = asyncio.create_task(
            bridge.get_server_async("s1", timeout_s=5.0))
        await asyncio.to_thread(entered.wait, 2)
        with pytest.raises(bridge.MCPServerBusyError,
                           match="配置读取在途已满"):
            await bridge.get_server_async("s2", timeout_s=5.0)
        gate.set()
        assert (await first)["name"] == "s1"

    asyncio.run(scenario())
    _drain()


def test_outer_cancel_not_folded(monkeypatch):
    gate = threading.Event()
    entered = threading.Event()

    def gated_load(path=None):
        entered.set()
        gate.wait(5)
        return {}

    monkeypatch.setattr(store, "load_discovered", gated_load)

    async def scenario():
        task = asyncio.create_task(
            bridge.load_discovered_async(timeout_s=30.0))
        await asyncio.to_thread(entered.wait, 2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())
    assert bridge._DISCOVER_SECRET_INFLIGHT == 1
    gate.set()
    _drain()


def test_real_store_roundtrip_async(tmp_path, monkeypatch):
    cfg_path = tmp_path / "servers.json"
    cfg_path.write_text(json.dumps({"servers": [
        {"name": "s1", "transport": "http",
         "url": "http://127.0.0.1:9/one", "enabled": True}]}),
        encoding="utf-8")
    monkeypatch.setenv("JARVIS_MCP_CONFIG_PATH", str(cfg_path))

    async def scenario():
        cfg = await bridge.get_server_async("s1")
        missing = await bridge.get_server_async("nope")
        empty = await bridge.load_discovered_async()
        await bridge.save_discovered_async(
            "s1", [{"name": "t1"}], {"server": "s1"})
        loaded = await bridge.load_discovered_async()
        return cfg, missing, empty, loaded

    cfg, missing, empty, loaded = asyncio.run(scenario())
    assert cfg["name"] == "s1"
    assert cfg["enabled"] is True
    assert missing is None
    assert empty == {}
    assert loaded["s1"]["tools"][0]["name"] == "t1"
    _drain()


def test_gateway_async_sites_use_async_store():
    src = pathlib.Path(
        "src/gateway/mcp.py").read_text(encoding="utf-8")
    assert "await _get_server_async(name, owner)" in src
    assert "await _load_discovered_async(owner)" in src
    assert "await _save_discovered_async(" in src
    assert '"mcp_store_busy"' in src
    # async 面不得再裸同步读：剩余 store.get_server 只许在
    # 同步 def 端点与 _exec 执行线程 _authorize 内（共 2 处
    # 带 _fresh_now/同步端点形态，async 端点直调已清零）。
    assert "cfg = store.get_server(name)" not in src
    assert "_fresh = store.get_server(name)" not in src
