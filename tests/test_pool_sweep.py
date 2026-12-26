"""Pool/queue bounded sweep: caller/config-derived sizes must be capped."""
import asyncio
import queue
import threading
import time

import pytest


def test_bounded_workers_clamps():
    from src.common.pool_bounds import bounded_workers

    assert bounded_workers(None, default=4) == 4
    assert bounded_workers(0, default=4) == 4
    assert bounded_workers(-5) == 1
    assert bounded_workers(100000) == 32
    assert bounded_workers("bad", default=3) == 3
    assert bounded_workers(True, default=3) == 3
    assert bounded_workers(8, cap=4) == 4


def test_goal_max_parallel_zero_and_huge_capped(monkeypatch):
    import concurrent.futures

    from src.ai.goal_task_graph import GoalDefinition, GoalTaskGraph, TaskNode

    captured = []
    real = concurrent.futures.ThreadPoolExecutor

    def fake(*args, **kwargs):
        # 后台审计 prune 等也会建池（max_workers=1）：记录全部，
        # 目标图执行器是 execute_graph 的首个池。
        captured.append(kwargs.get("max_workers"))
        return real(max_workers=1)

    monkeypatch.setattr(concurrent.futures, "ThreadPoolExecutor", fake)
    graph = GoalTaskGraph(provider=object(), goal=GoalDefinition(id="g-pool", description="x"), enable_observability=False)
    graph.tasks["t1"] = TaskNode(id="t1", description="do")
    graph.goal_tasks["g-pool"] = ["t1"]
    out = graph.execute_graph("g-pool", lambda agent, desc: {"status": "completed"},
                              max_parallel=0)
    assert out["results"]
    assert captured[0] == 3  # 0=未指定哨兵回落默认
    graph2 = GoalTaskGraph(provider=object(), goal=GoalDefinition(id="g-pool2", description="x"), enable_observability=False)
    graph2.tasks["t1"] = TaskNode(id="t1", description="do")
    graph2.goal_tasks["g-pool2"] = ["t1"]
    captured.clear()
    graph2.execute_graph("g-pool2", lambda agent, desc: {"status": "completed"},
                         max_parallel=100000)
    assert captured[0] == 32


def test_employee_pool_huge_workers_capped(monkeypatch):
    import src.ai.employee as emp_mod

    captured = {}
    real = emp_mod.ThreadPoolExecutor

    def fake(*args, **kwargs):
        captured["max_workers"] = kwargs.get("max_workers")
        return real(max_workers=1)

    monkeypatch.setattr(emp_mod, "ThreadPoolExecutor", fake)
    pool = emp_mod.AgentPool.__new__(emp_mod.AgentPool)
    pool.employees = {}
    pool.execute_parallel([], max_workers=100000)
    assert captured["max_workers"] == 32


def test_ingest_workers_capped():
    from src.knowledge.ingest_jobs import IngestJobManager

    manager = IngestJobManager(service_factory=lambda: None, max_workers=100000)
    try:
        assert manager._executor._max_workers <= 8
    finally:
        manager.shutdown()


def test_export_singleton_queue_bounded():
    from src.gateway.export_pool import get_export_pool, reset_export_pool

    reset_export_pool()
    try:
        assert get_export_pool().max_queue == 4
    finally:
        reset_export_pool()


def test_voice_put_drop_oldest_bounds():
    from src.voice.session import _put_drop_oldest

    inbox = queue.Queue(maxsize=3)
    for i in range(10):
        _put_drop_oldest(inbox, i)
    assert inbox.qsize() == 3
    assert [inbox.get() for _ in range(3)] == [7, 8, 9]


@pytest.mark.asyncio
async def test_chat_stream_queue_backpressure():
    from src.ai.providers import TurnCancelToken
    from src.gateway.chat import _stream_with_cancel

    produced = {"n": 0}

    def source():
        for i in range(500):
            produced["n"] += 1
            yield i

    token = TurnCancelToken()
    stream = _stream_with_cancel(source(), token)
    assert await stream.__anext__() == 0
    await asyncio.sleep(0.3)
    # Bounded queue: producer must block, not dump all 500 into memory.
    assert produced["n"] < 200
    await stream.aclose()
    deadline = time.time() + 2
    while time.time() < deadline and threading.active_count() > 1:
        await asyncio.sleep(0.05)
