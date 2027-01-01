"""I/J v29: MCP bridge 阻塞调用隔离 + 会话淘汰不伤在途。

v28 把授权复核移进串行锁内后，复核（读盘/保险库）与秘钥
解析仍在 loop 线程同步执行：一次慢授权堵住全部 server
（实测其他 server 等 2.3s），调用方超时也打不断。现阻塞
调用移专用有界线程池，仍在锁内执行前完成、撤销窗口不
重开，满员 fail-fast busy 不堆线程。

另两处同簇：adapter 缓存淘汰曾断掉正在执行的会话（实测
在途 srv0 被 evict disconnect）；指纹切换时 disconnect
挂死毒化同名 server（每次调用重试同一挂死断开烧满
timeout）。现淘汰只选空闲会话、全部在途允许暂时超限，
断开先摘缓存再有界等待。
"""
import asyncio
import sys
import threading
import time
import types

import pytest

import src.mcp_client.bridge as bridge
from src.mcp_client.bridge import MCPRevokedError, MCPServerBusyError, _LoopRunner

CFG = {"name": "s1", "transport": "http",
       "url": "http://127.0.0.1:9/one", "enabled": True}
CFG2 = dict(CFG, name="s2")


def _install_fake(monkeypatch, started, disconnects,
                  hang_disconnect_names=()):
    class FakeConfig:
        @classmethod
        def from_store_cfg(cls, cfg):
            return cfg

    class FakeAdapter:
        def __init__(self, servers):
            self.cfg = next(iter(servers.values()))

        async def disconnect_all(self):
            disconnects.append(self.cfg.get("name"))
            if self.cfg.get("name") in hang_disconnect_names:
                await asyncio.sleep(3600)

        async def call_tool(self, name, tool, arguments, **kw):
            started.append((name, tool))
            return types.SimpleNamespace(
                content=[types.SimpleNamespace(text="ok")],
                is_error=False, structured_content=None)

    fake = types.ModuleType("src.adapters.mcp.mcp_adapter")
    fake.MCPAdapter = FakeAdapter
    fake.MCPServerConfig = FakeConfig
    monkeypatch.setitem(
        sys.modules, "src.adapters.mcp.mcp_adapter", fake)


def _spawn(runner, cfg, box, key, authorize=None):
    def call():
        try:
            box[key] = runner.run(
                lambda: runner._call(cfg, "fast", {},
                                     authorize=authorize),
                timeout=30)
        except BaseException as exc:  # noqa: BLE001 - 记录给断言
            box[key] = exc
    thread = threading.Thread(target=call)
    thread.start()
    return thread


def test_slow_authorize_does_not_block_other_server(monkeypatch):
    started, disconnects = [], []
    _install_fake(monkeypatch, started, disconnects)
    runner, box = _LoopRunner(), {}

    def slow_authorize():
        time.sleep(0.8)
        return CFG

    thread = _spawn(runner, CFG, box, "slow", slow_authorize)
    time.sleep(0.15)  # 慢授权已在途
    begin = time.time()
    assert runner.run(
        lambda: runner._call(CFG2, "fast", {}), timeout=10) == "ok"
    assert time.time() - begin < 0.4, "慢授权不得堵其他 server"
    thread.join(timeout=10)
    assert box["slow"] == "ok"
    assert runner._blocking_inflight == 0, "阻塞槽须释放不漏"


def test_blocking_cap_fails_fast_busy_not_thread_pileup(monkeypatch):
    started, disconnects = [], []
    _install_fake(monkeypatch, started, disconnects)
    monkeypatch.setenv("JARVIS_MCP_MAX_BLOCKING_IN_FLIGHT", "1")
    runner, box = _LoopRunner(), {}
    release = threading.Event()

    def hung_authorize():
        release.wait(timeout=10)
        return CFG

    thread = _spawn(runner, CFG, box, "hung", hung_authorize)
    deadline = time.time() + 5
    while runner._blocking_inflight < 1 and time.time() < deadline:
        time.sleep(0.01)
    assert runner._blocking_inflight == 1
    begin = time.time()
    with pytest.raises(MCPServerBusyError):
        runner.run(
            lambda: runner._call(CFG2, "fast", {},
                                 authorize=lambda: CFG2),
            timeout=10)
    assert time.time() - begin < 1.0, "满员须 fail-fast 不排队堆线程"
    assert ("s2", "fast") not in started, "busy 拒绝不得碰 adapter"
    release.set()
    thread.join(timeout=10)
    assert box["hung"] == "ok"
    # 槽释放后同一调用可恢复
    assert runner.run(
        lambda: runner._call(CFG2, "fast", {},
                             authorize=lambda: CFG2),
        timeout=10) == "ok"


def test_revocation_still_refused_after_thread_move(monkeypatch):
    started, disconnects = [], []
    _install_fake(monkeypatch, started, disconnects)
    runner = _LoopRunner()

    def revoked():
        raise PermissionError("已停用，拒绝调用（撤销即失效）。")

    with pytest.raises(MCPRevokedError):
        runner.run(
            lambda: runner._call(CFG, "fast", {}, authorize=revoked),
            timeout=10)
    assert started == [], "撤销仍须在碰 adapter 前拒绝"


def test_eviction_skips_in_use_and_all_busy_exceeds(monkeypatch):
    started, disconnects = [], []
    _install_fake(monkeypatch, started, disconnects)
    runner = _LoopRunner()

    class Idle:
        def __init__(self, name):
            self.name = name

        async def disconnect_all(self):
            disconnects.append(self.name)

    for i in range(512):
        runner._adapters[f"srv{i}"] = ("fp", Idle(f"srv{i}"))
    runner._server_inflight["srv0"] = 1  # 最旧的正在执行
    assert runner.run(
        lambda: runner._call(dict(CFG, name="new"), "fast", {}),
        timeout=10) == "ok"
    assert "srv0" not in disconnects, "在途会话绝不淘汰断开"
    assert disconnects == ["srv1"], "应淘汰最旧空闲会话"
    assert "srv0" in runner._adapters
    # 全部在途：允许暂时超限，不牺牲在途调用
    for key in list(runner._adapters):
        runner._server_inflight[key] = 1
    assert runner.run(
        lambda: runner._call(dict(CFG, name="new2"), "fast", {}),
        timeout=10) == "ok"
    assert len(runner._adapters) == 513
    assert disconnects == ["srv1"]


def test_hung_disconnect_on_fingerprint_switch_not_poison(
        monkeypatch):
    started, disconnects = [], []
    _install_fake(monkeypatch, started, disconnects,
                  hang_disconnect_names={"s1"})
    monkeypatch.setattr(bridge, "_DISCONNECT_TIMEOUT_S", 0.2)
    runner = _LoopRunner()
    assert runner.run(
        lambda: runner._call(CFG, "fast", {}), timeout=10) == "ok"
    changed = dict(CFG, url="http://127.0.0.1:9/two")
    begin = time.time()
    assert runner.run(
        lambda: runner._call(changed, "fast", {}),
        timeout=10) == "ok"
    assert time.time() - begin < 2.0, "挂死断开须有界不烧满 timeout"
    # 新会话已缓存，后续调用不再重试挂死断开
    assert runner.run(
        lambda: runner._call(changed, "fast", {}),
        timeout=10) == "ok"
    assert disconnects == ["s1"]
