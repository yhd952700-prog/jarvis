"""I/J v34: 网关直调读路径秘钥解析不得阻塞 loop。

v33 修了 discover，但 gateway async 端点 mcp_server_call
读路径仍同步调 store.resolve_server_secrets（保险库阻塞
读）：探针慢秘钥 1.2s 让 loop 心跳停摆 1.21s，挂死无界。
修复：bridge 公开 resolve_server_secrets_async（有界线程
池+时限+满员 busy+槽位线程真结束才释放），网关读路径
改走它，busy 503 retryable、超时/失败 403 fail-closed。
"""
import asyncio
import pathlib
import threading
import time

import pytest

import src.mcp_client.bridge as bridge
import src.mcp_client.store as store

CFG = {"name": "s1", "transport": "http",
       "url": "http://127.0.0.1:9/one", "enabled": True}


def _drain():
    deadline = time.monotonic() + 2
    while bridge._DISCOVER_SECRET_INFLIGHT and \
            time.monotonic() < deadline:
        time.sleep(0.01)
    assert bridge._DISCOVER_SECRET_INFLIGHT == 0


def test_slow_secret_does_not_block_loop(monkeypatch):
    seen = {}

    def slow_secret(cfg, space_id=None):
        seen["space_id"] = space_id
        time.sleep(0.6)
        return {**cfg, "resolved": True}

    monkeypatch.setattr(store, "resolve_server_secrets", slow_secret)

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
        out = await bridge.resolve_server_secrets_async(
            dict(CFG), space_id="sp1", timeout_s=5.0)
        await hb
        return out, gaps

    out, gaps = asyncio.run(scenario())
    assert out["resolved"] is True
    assert seen["space_id"] == "sp1"
    assert max(gaps) < 0.3
    _drain()


def test_secret_timeout_bounded_slot_held(monkeypatch):
    gate = threading.Event()

    def hung_secret(cfg, space_id=None):
        gate.wait(5)
        return cfg

    monkeypatch.setattr(store, "resolve_server_secrets", hung_secret)
    started = time.monotonic()
    with pytest.raises(TimeoutError):
        asyncio.run(bridge.resolve_server_secrets_async(
            dict(CFG), timeout_s=0.15))
    assert time.monotonic() - started < 0.6
    assert bridge._DISCOVER_SECRET_INFLIGHT == 1
    gate.set()
    _drain()


def test_secret_error_and_invalid_timeout(monkeypatch):
    def bad_secret(cfg, space_id=None):
        raise ValueError("vault ref missing")

    monkeypatch.setattr(store, "resolve_server_secrets", bad_secret)
    with pytest.raises(ValueError, match="vault ref missing"):
        asyncio.run(bridge.resolve_server_secrets_async(
            dict(CFG), timeout_s=5.0))
    _drain()
    for bad in (0, -1, float("nan"), float("inf"), "5", True):
        with pytest.raises(ValueError, match="有限正秒数"):
            asyncio.run(bridge.resolve_server_secrets_async(
                dict(CFG), timeout_s=bad))
    _drain()


def test_secret_pool_full_busy(monkeypatch):
    gate = threading.Event()
    entered = threading.Event()

    def gated_secret(cfg, space_id=None):
        entered.set()
        gate.wait(5)
        return cfg

    monkeypatch.setattr(store, "resolve_server_secrets", gated_secret)
    monkeypatch.setenv("JARVIS_MCP_MAX_BLOCKING_IN_FLIGHT", "1")

    async def scenario():
        first = asyncio.create_task(
            bridge.resolve_server_secrets_async(
                dict(CFG), timeout_s=5.0))
        await asyncio.to_thread(entered.wait, 2)
        with pytest.raises(bridge.MCPServerBusyError,
                           match="秘钥解析在途已满"):
            await bridge.resolve_server_secrets_async(
                {**CFG, "name": "s2"}, timeout_s=5.0)
        gate.set()
        assert (await first)["name"] == "s1"

    asyncio.run(scenario())
    _drain()


def test_outer_cancel_not_folded(monkeypatch):
    gate = threading.Event()
    entered = threading.Event()

    def gated_secret(cfg, space_id=None):
        entered.set()
        gate.wait(5)
        return cfg

    monkeypatch.setattr(store, "resolve_server_secrets", gated_secret)

    async def scenario():
        task = asyncio.create_task(
            bridge.resolve_server_secrets_async(
                dict(CFG), timeout_s=30.0))
        await asyncio.to_thread(entered.wait, 2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())
    assert bridge._DISCOVER_SECRET_INFLIGHT == 1
    gate.set()
    _drain()


def test_gateway_read_path_uses_async_resolver():
    src = pathlib.Path(
        "src/gateway/mcp.py").read_text(encoding="utf-8")
    assert "store.resolve_server_secrets(" not in src
    assert "resolve_server_secrets_async(" in src
    assert '"mcp_server_busy"' in src
