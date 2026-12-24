"""Windows 冻结修复片1（CA 修复顺序①③）回归。

① 插件后台激活 + 指标评估延后到预热同款空闲窗（gate），插件逐个
   让出；延后期间状态如实 pending、绝不假报已激活，放行后全部
   处理完、失败可观测。
③ logging 中间件零内联 import（导入锁等待冻结事件循环，L06 实证）；
   api_usage 写移出事件循环（有界队列单写者），不丢、不双写、
   关机 flush 落盘。
"""
from __future__ import annotations

import ast
import os
import threading
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "src" / "gateway" / "main.py"


def _fake_reg(kp, outcomes):
    infos = [
        SimpleNamespace(
            plugin_id=pid, kernel_type="plugin",
            status=kp.PluginStatus.REGISTERED, error=None,
        )
        for pid in outcomes
    ]
    calls = []

    class _Reg:
        def list_plugins(self):
            return list(infos)

        def activate_plugin(self, plugin_id):
            calls.append(plugin_id)
            if outcomes[plugin_id]:
                return SimpleNamespace(
                    status=kp.PluginStatus.ACTIVE, error=None)
            return SimpleNamespace(
                status=kp.PluginStatus.FAILED, error="boom")

    return _Reg(), calls


def test_plugin_activation_waits_for_gate_then_completes():
    import src.kernels.plugin as kp

    reg, calls = _fake_reg(
        kp, {"p1": True, "p2": False, "p3": True})
    gate_entered = threading.Event()
    release = threading.Event()

    def gate():
        gate_entered.set()
        release.wait(5.0)
        return True

    try:
        scheduled = kp._schedule_plugin_auto_start(
            reg, gate=gate, yield_seconds=0.0)
        assert scheduled is True
        assert gate_entered.wait(5.0)
        # 延后窗内：如实 pending + total 已知，零激活、绝不假报。
        status = kp.plugin_auto_start_status()
        assert status["status"] == "pending", status
        assert status["total"] == 3, status
        assert status["activated"] == 0, status
        assert status["pending"] == 3, status
        assert status["deferred"] is True, status
        assert calls == []
        release.set()
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            status = kp.plugin_auto_start_status()
            if status["status"] == "done":
                break
            time.sleep(0.01)
        assert status["status"] == "done", status
        assert status["activated"] == 2, status
        assert status["failed"] == 1, status
        assert status["failures"][0]["plugin_id"] == "p2"
        assert calls == ["p1", "p2", "p3"]
    finally:
        release.set()
        kp.stop_plugin_auto_start(timeout=5.0)


def test_plugin_activation_yields_between_plugins():
    import src.kernels.plugin as kp

    reg, calls = _fake_reg(kp, {"p1": True, "p2": True, "p3": True})
    sleeps = []
    kp._activate_disk_plugins(
        reg, yield_seconds=0.3, sleep=sleeps.append)
    assert calls == ["p1", "p2", "p3"]
    # 让出只在插件之间：3 个插件 2 次让出，首前末后不白等。
    assert sleeps == [0.3, 0.3]


def test_plugin_gate_refusal_activates_nothing():
    import src.kernels.plugin as kp

    reg, calls = _fake_reg(kp, {"p1": True})
    kp._activate_disk_plugins(reg, gate=lambda: False)
    assert calls == []
    status = kp.plugin_auto_start_status()
    assert status["status"] == "stopped", status
    assert status["activated"] == 0, status


def test_logging_middleware_has_no_inline_import():
    tree = ast.parse(MAIN.read_text(encoding="utf-8"))
    targets = {"logging_middleware", "metrics_middleware"}
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.AsyncFunctionDef) and node.name in targets:
            found.add(node.name)
            for inner in ast.walk(node):
                assert not isinstance(
                    inner, (ast.Import, ast.ImportFrom)), (
                    f"{node.name} 内联 import 在事件循环上等导入锁："
                    f"line {inner.lineno}")
    assert found == targets


def test_gateway_wires_idle_gate_for_plugins_and_metrics():
    source = MAIN.read_text(encoding="utf-8")
    # 插件激活必须带空闲窗 gate 调度，不再就绪前即起连跑。
    assert "auto_start_gate=" in source
    # 指标评估导入 prometheus 前必须先过同一空闲窗。
    metrics_at = source.index("def _metrics_evaluator")
    import_at = source.index(
        "from ..observability.metrics import", metrics_at)
    gate_at = source.index("_wait_background_idle_window", metrics_at)
    assert gate_at < import_at


def _scope(template):
    return {"route": SimpleNamespace(path=template)}


def test_api_usage_enqueue_off_caller_thread_and_flush_persists(tmp_path):
    from src.observability.api_usage import ApiUsageStore

    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start() is True
    write_started = threading.Event()
    release_write = threading.Event()
    writer_threads = []
    original = store._write_one

    def blocking_write(item):
        writer_threads.append(threading.current_thread().name)
        write_started.set()
        release_write.wait(5.0)
        return original(item)

    store._write_one = blocking_write
    started = time.monotonic()
    accepted = store.enqueue(
        "GET", _scope("/v1/spaces"), 200, {"user-agent": "Mozilla"})
    elapsed = time.monotonic() - started
    # 调用方（事件循环）不被 SQLite 写阻塞。
    assert accepted is True
    assert elapsed < 0.5, elapsed
    assert write_started.wait(5.0)
    assert writer_threads
    assert writer_threads[0] != threading.current_thread().name
    release_write.set()
    assert store.flush(timeout=5.0) is True
    snapshot = store.snapshot()
    assert snapshot["total_calls"] == 1, snapshot
    assert snapshot["dropped_writes"] == 0, snapshot
    # 非登记面零入队、零写入。
    assert store.enqueue("GET", _scope("/v1/health"), 200, {}) is False
    assert store.snapshot()["total_calls"] == 1


def test_api_usage_queue_full_drops_observably(tmp_path):
    from src.observability.api_usage import ApiUsageStore

    store = ApiUsageStore(str(tmp_path / "usage.db"), queue_maxsize=1)
    store._ensure_writer = lambda: None  # 队列不排空，验有界+丢弃计数
    assert store.enqueue("GET", _scope("/v1/spaces"), 200, {}) is True
    assert store.enqueue("GET", _scope("/v1/spaces"), 200, {}) is False
    assert store.snapshot()["dropped_writes"] >= 1


def test_owner_activity_file_touch_is_throttled(tmp_path):
    from src.ai import resource_steward as steward

    target = tmp_path / "activity"
    steward.set_activity_file(target)
    try:
        steward.note_owner_activity()
        assert target.is_file()
        old = time.time() - 3600
        os.utime(target, (old, old))
        steward.note_owner_activity()
        # 节流窗内不重复 touch（中间件每请求调用，文件系统不进热路径）。
        assert abs(target.stat().st_mtime - old) < 2.0
    finally:
        steward.set_activity_file(None)
