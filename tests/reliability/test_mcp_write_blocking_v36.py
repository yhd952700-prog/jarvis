"""I/J v36: 写路径 async 同步执行不得阻塞 loop。

v35 隔离了 store 读，但 gateway async 写端点仍同步
request_write_call/write_call_status/execute_write_call
（执行含同步工具调用最长等满配置 timeout）+ 保险库
预检/agent_space DB 读：探针慢执行 1.2s 让 loop 心跳
停摆 1.249s。修复：approval_flow async 包装走 bridge
有界池（建单/状态 10s、执行无时限等真结束防弃等烧
claim、满员 claim 前 fail-fast busy），网关满员/超时
503 retryable mcp_write_busy，执行工具自身 TimeoutError
不折 busy，暂停异常释放 claim 语义不变。
"""
import asyncio
import pathlib
import threading
import time

import pytest

import src.mcp_client.bridge as bridge
from src.mcp_client import approval_flow
from src.workflow.store import WorkflowStore


def _drain():
    deadline = time.monotonic() + 3
    while bridge._DISCOVER_SECRET_INFLIGHT and \
            time.monotonic() < deadline:
        time.sleep(0.01)
    assert bridge._DISCOVER_SECRET_INFLIGHT == 0


def _approved(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    store = WorkflowStore(str(tmp_path / "wf.db"))
    rec = approval_flow.request_write_call(
        server="s1", tool="write_thing", arguments={"x": 1},
        submitted_by="owner", owner_account_id="owner", store=store)
    approval_flow.decide_write_call(
        rec["approval_id"], approver="owner", approved=True,
        store=store)
    return store, rec["approval_id"]


def test_slow_write_execute_does_not_block_loop(tmp_path, monkeypatch):
    store, approval_id = _approved(tmp_path, monkeypatch)

    def slow_exec(server, tool, args):
        time.sleep(0.6)
        return "done"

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
        out = await approval_flow.execute_write_call_async(
            approval_id, executor=slow_exec, store=store,
            actor="owner")
        await hb
        return out, gaps

    out, gaps = asyncio.run(scenario())
    assert out["executed"] is True
    assert out["result"] == "done"
    assert max(gaps) < 0.3
    _drain()


def test_request_and_status_async_roundtrip_reuse(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    store = WorkflowStore(str(tmp_path / "wf.db"))

    async def scenario():
        first = await approval_flow.request_write_call_async(
            server="s1", tool="write_thing", arguments={"x": 1},
            submitted_by="owner", owner_account_id="owner",
            store=store)
        again = await approval_flow.request_write_call_async(
            server="s1", tool="write_thing", arguments={"x": 1},
            submitted_by="owner", owner_account_id="owner",
            store=store)
        status = await approval_flow.write_call_status_async(
            first["approval_id"], store=store)
        missing = await approval_flow.write_call_status_async(
            "ap_nope", store=store)
        return first, again, status, missing

    first, again, status, missing = asyncio.run(scenario())
    assert first["status"] == "pending"
    assert again["approval_id"] == first["approval_id"]
    assert again["reused"] is True
    assert status["status"] == "pending"
    assert status["executed"] is False
    assert missing is None
    _drain()


def test_pool_full_busy_before_claim(tmp_path, monkeypatch):
    store, approval_id = _approved(tmp_path, monkeypatch)
    gate = threading.Event()
    entered = threading.Event()
    calls = []

    def gated_exec(server, tool, args):
        calls.append(tool)
        entered.set()
        gate.wait(5)
        return "done"

    monkeypatch.setenv("JARVIS_MCP_MAX_BLOCKING_IN_FLIGHT", "1")

    async def scenario():
        first = asyncio.create_task(
            approval_flow.execute_write_call_async(
                approval_id, executor=gated_exec, store=store,
                actor="owner"))
        await asyncio.to_thread(entered.wait, 2)
        # 满员：第二个执行在 claim 前被拒，工具不碰、单不烧。
        with pytest.raises(bridge.MCPServerBusyError,
                           match="写审批执行在途已满"):
            await approval_flow.execute_write_call_async(
                approval_id, executor=gated_exec, store=store,
                actor="owner")
        gate.set()
        return await first

    out = asyncio.run(scenario())
    assert out["executed"] is True
    assert calls == ["write_thing"]
    _drain()
    # 已执行单再调如实 already_executed，不二次执行。
    again = asyncio.run(approval_flow.execute_write_call_async(
        approval_id, executor=gated_exec, store=store, actor="owner"))
    assert again["executed"] is False
    assert again["reason"] == "already_executed"
    assert calls == ["write_thing"]
    _drain()


class _Pause(Exception):
    pass


def test_pause_releases_claim_and_tool_timeout_not_folded(
        tmp_path, monkeypatch):
    store, approval_id = _approved(tmp_path, monkeypatch)

    def pause_exec(server, tool, args):
        raise _Pause("vault pending")

    with pytest.raises(_Pause):
        asyncio.run(approval_flow.execute_write_call_async(
            approval_id, executor=pause_exec, store=store,
            actor="owner", pause_exceptions=(_Pause,)))
    _drain()
    status = approval_flow.write_call_status(approval_id, store=store)
    assert status["executed"] is False

    def timeout_exec(server, tool, args):
        raise TimeoutError("tool own timeout")

    with pytest.raises(TimeoutError, match="tool own timeout"):
        asyncio.run(approval_flow.execute_write_call_async(
            approval_id, executor=timeout_exec, store=store,
            actor="owner"))
    _drain()


def test_outer_cancel_thread_continues_once(tmp_path, monkeypatch):
    store, approval_id = _approved(tmp_path, monkeypatch)
    gate = threading.Event()
    entered = threading.Event()
    calls = []

    def gated_exec(server, tool, args):
        calls.append(tool)
        entered.set()
        gate.wait(5)
        return "done"

    async def scenario():
        task = asyncio.create_task(
            approval_flow.execute_write_call_async(
                approval_id, executor=gated_exec, store=store,
                actor="owner"))
        await asyncio.to_thread(entered.wait, 2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())
    # 线程未结束槽位不释放，执行在后台真完成只一次。
    assert bridge._DISCOVER_SECRET_INFLIGHT == 1
    gate.set()
    _drain()
    status = approval_flow.write_call_status(approval_id, store=store)
    assert status["executed"] is True
    assert calls == ["write_thing"]


def test_run_blocking_invalid_timeout():
    for bad in (0, -1, float("nan"), float("inf"), "5", True):
        with pytest.raises(ValueError, match="有限正秒数"):
            asyncio.run(bridge.run_blocking_async(
                lambda: None, timeout_s=bad,
                busy_label="x", timeout_label="x"))
    _drain()


def test_gateway_write_sites_use_async():
    src = pathlib.Path(
        "src/gateway/mcp.py").read_text(encoding="utf-8")
    assert "approval_flow.request_write_call_async(" in src
    assert "approval_flow.write_call_status_async(" in src
    assert "approval_flow.execute_write_call_async(" in src
    assert '"mcp_write_busy"' in src
    assert "map_timeout=False" in src
    assert "approval_flow.request_write_call(\n" not in src
    assert "approval_flow.write_call_status(payload" not in src
    assert "approval_flow.execute_write_call(\n" not in src
    assert "vault_pause = preflight_vault_execution(" not in src
    assert "_actual_space = agent_space_id(" not in src
