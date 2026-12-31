"""MCP sweep3: store cross-process RMW + bridge runner concurrency."""
import asyncio
import multiprocessing as mp
import sys
import threading
import time
import types

import pytest

from src.mcp_client import store
from src.mcp_client.bridge import _LoopRunner


def _add_many(args):
    path, idx, count = args
    from pathlib import Path
    from src.mcp_client import store as st
    for j in range(count):
        st.add_server({"name": f"s{idx}-{j}", "transport": "http",
                       "url": "http://127.0.0.1:9/mcp", "enabled": False},
                      path=Path(path))


def _save_discovered_many(args):
    path, idx, count = args
    from pathlib import Path
    from src.mcp_client import store as st
    for j in range(count):
        st.save_discovered(f"s{idx}-{j}", [{"name": "t"}], {},
                           path=Path(path))


def test_add_server_cross_process_no_lost_update(tmp_path):
    path = tmp_path / "servers.json"
    ctx = mp.get_context("fork")
    with ctx.Pool(6) as pool:
        pool.map(_add_many, [(str(path), i, 4) for i in range(6)])
    names = {s["name"] for s in store.load_servers(path)}
    assert names == {f"s{i}-{j}" for i in range(6) for j in range(4)}


def test_save_discovered_cross_process_no_lost_update(tmp_path):
    path = tmp_path / "discovered.json"
    ctx = mp.get_context("fork")
    with ctx.Pool(6) as pool:
        pool.map(_save_discovered_many,
                 [(str(path), i, 4) for i in range(6)])
    data = store.load_discovered(path)
    assert set(data) == {f"s{i}-{j}" for i in range(6) for j in range(4)}


def test_runner_timeout_cancels_coroutine():
    runner = _LoopRunner()
    cancelled = threading.Event()

    async def slow():
        try:
            await asyncio.sleep(30)
        except asyncio.CancelledError:
            cancelled.set()
            raise

    with pytest.raises((TimeoutError, asyncio.TimeoutError)):
        runner.run(lambda: slow(), timeout=0.2)
    assert cancelled.wait(timeout=3), "timeout后协程仍在续跑"


def test_fingerprint_switch_waits_for_inflight(monkeypatch):
    events = []
    release = threading.Event()
    seq = [0]

    class FakeConfig:
        @classmethod
        def from_store_cfg(cls, cfg):
            return cfg

    class FakeAdapter:
        def __init__(self, servers):
            seq[0] += 1
            self.ident = seq[0]
            events.append(("init", self.ident))

        async def disconnect_all(self):
            events.append(("disconnect", self.ident))

        async def call_tool(self, name, tool, arguments, **kw):
            events.append(("start", self.ident, tool))
            if tool == "slow":
                while not release.is_set():
                    await asyncio.sleep(0.01)
            events.append(("end", self.ident, tool))
            return types.SimpleNamespace(
                content=[types.SimpleNamespace(text="ok")],
                is_error=False, structured_content=None)

    fake = types.ModuleType("src.adapters.mcp.mcp_adapter")
    fake.MCPAdapter = FakeAdapter
    fake.MCPServerConfig = FakeConfig
    monkeypatch.setitem(sys.modules, "src.adapters.mcp.mcp_adapter", fake)

    runner = _LoopRunner()
    cfg1 = {"name": "s1", "transport": "http",
            "url": "http://127.0.0.1:9/one", "enabled": True}
    cfg2 = dict(cfg1, url="http://127.0.0.1:9/two")
    results = {}

    def call(key, cfg, tool):
        results[key] = runner.run(
            lambda: runner._call(cfg, tool, {}), timeout=10)

    t1 = threading.Thread(target=call, args=("a", cfg1, "slow"))
    t1.start()
    deadline = time.time() + 5
    while ("start", 1, "slow") not in events and time.time() < deadline:
        time.sleep(0.01)
    assert ("start", 1, "slow") in events
    t2 = threading.Thread(target=call, args=("b", cfg2, "fast"))
    t2.start()
    time.sleep(0.4)
    assert ("disconnect", 1) not in events, events
    assert not any(e[0] == "start" and e[2] == "fast" for e in events)
    release.set()
    t1.join(timeout=10)
    t2.join(timeout=10)
    assert results == {"a": "ok", "b": "ok"}
    assert events.index(("end", 1, "slow")) < events.index(
        ("disconnect", 1))
    assert events.index(("disconnect", 1)) < events.index(
        ("start", 2, "fast"))
