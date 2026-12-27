"""Halt-check guards (2026-12-27): residual shutdown shapes fail closed."""
import threading

import pytest


def test_export_pool_fake_shutdown_flag_actually_halts():
    from src.gateway.export_pool import ExportPool

    pool = ExportPool()
    pool._shutdown = "false"
    pool.shutdown(wait=False)
    assert pool._shutdown is True
    with pytest.raises(RuntimeError):
        pool.submit(lambda: 1)


def test_export_pool_garbage_workers_and_queue_do_not_crash_halt():
    from src.gateway.export_pool import ExportPool

    pool = ExportPool()
    pool._workers = [object(), {"secret": 1}]
    pool._tasks = "garbage"
    pool.shutdown(wait=True)
    assert pool._shutdown is True


def test_ingest_shutdown_garbage_executor_does_not_crash():
    from src.knowledge.ingest_jobs import IngestJobManager

    mgr = object.__new__(IngestJobManager)
    mgr._lock = threading.Lock()
    mgr._executor = {"secret": 1}
    mgr.shutdown()
    assert mgr._executor is None


def test_durable_shutdown_judged_active_and_dbos():
    from src.workflow.durable import DurableUnavailableError, _SegmentRunner

    runner = _SegmentRunner()
    runner._active = -5
    runner._dbos = {"secret": 1}
    runner.shutdown()
    assert runner._dbos is None

    runner = _SegmentRunner()
    runner._active = "false"
    with pytest.raises(DurableUnavailableError):
        runner.shutdown()

    runner = _SegmentRunner()
    runner._active = 2
    with pytest.raises(DurableUnavailableError):
        runner.shutdown()


def test_preview_stop_garbage_registry_and_records():
    from src.ai.preview_server import PreviewServerManager

    mgr = PreviewServerManager.__new__(PreviewServerManager)
    mgr._lock = threading.Lock()
    mgr._servers = [1, 2]
    assert mgr.stop(None) == []

    mgr = PreviewServerManager.__new__(PreviewServerManager)
    mgr._lock = threading.Lock()
    mgr._servers = {"a": "garbage", "b": {"secret": 1}}
    assert mgr.stop(None) == []
    assert set(mgr._servers) == {"a", "b"}


def test_tracing_shutdown_garbage_apps_registry():
    from src.observability import tracing

    tracing._instrumented_apps = "garbage"
    tracing.shutdown_tracing()
    assert len(tracing._instrumented_apps) == 0
