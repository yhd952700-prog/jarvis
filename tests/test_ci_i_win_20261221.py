"""I片A Windows L04/L06 星饿根因钉子（2026-12-21）。

run 50909924529：网关 22:13:11 后事件循环停滞约 7 分钟，watchdog
线程栈显示主线程卡在 rate_limiter -> limits MemoryStorage
__schedule_expiry -> threading.Timer.start() -> _started.wait()。
这是 D-1「新线程跑不起来」同一机制（anyio/默认池/identity lane
已护），限流计数逐请求在事件循环上建 Timer 线程未护。
"""

from __future__ import annotations

import asyncio
import logging
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_rate_counter_hit_spawns_no_timer_thread_per_hit(monkeypatch):
    from src.common.rate_counting import RateCounter

    counter = RateCounter(namespace="ci-i-win")
    counter.hit_bucket("k", capacity=100, refill_rate=10.0)

    real_timer = threading.Timer
    spawned = []

    class CountingTimer(real_timer):  # type: ignore[misc,valid-type]
        def __init__(self, *args, **kwargs):
            spawned.append(1)
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(threading, "Timer", CountingTimer)
    for _ in range(5):
        # limits 的 expiry timer 只有 10ms：间隔超过它，旧实现每次
        # hit 都判定 timer 已死并在调用线程上再建一条。
        time.sleep(0.02)
        hit = counter.hit_bucket("k", capacity=100, refill_rate=10.0)
        assert hit.allowed
    assert spawned == [], (
        f"rate-limit hit spawned {len(spawned)} Timer threads on the "
        "caller (event-loop) thread; D-1 stall mechanism"
    )


def test_rate_counter_prunes_expired_events_without_timer():
    from src.common.rate_counting import RateCounter

    counter = RateCounter(namespace="ci-i-win-prune")
    counter._prune_interval_s = 0.0  # test seam: prune on every hit
    for _ in range(3):
        counter.hit_moving("k", limit=10, window_seconds=0.05)
    storage = counter._storage
    assert sum(len(v) for v in storage.events.values()) == 3
    time.sleep(0.08)
    counter.hit_moving("k", limit=10, window_seconds=0.05)
    # 过期事件已被惰性修剪，只剩刚打入的 1 条，内存不靠 Timer 线程回收。
    assert sum(len(v) for v in storage.events.values()) == 1


def _run_timing_app(app, path="/ui2/"):
    from src.gateway.request_timing import RequestTimingMiddleware

    sent = []

    async def send(message):
        sent.append(message)

    async def receive():
        return {"type": "http.request", "body": b""}

    scope = {"type": "http", "method": "GET", "path": path, "headers": []}
    asyncio.run(RequestTimingMiddleware(app, slow_threshold_s=0.01)(
        scope, receive, send))
    return sent


def test_request_timing_logs_arrival_and_slow_segments(caplog):
    async def slow_app(scope, receive, send):
        await asyncio.sleep(0.03)
        await send({"type": "http.response.start", "status": 200,
                    "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    with caplog.at_level(logging.INFO, logger="src.gateway.request_timing"):
        sent = _run_timing_app(slow_app)
    assert sent[0]["status"] == 200
    text = caplog.text
    assert "evt=request.arrived" in text
    assert "path=/ui2/" in text
    assert "evt=request.slow" in text
    assert "handler_ms=" in text
    assert "body_ms=" in text
    assert "total_ms=" in text


def test_request_timing_fast_request_no_slow_log(caplog):
    async def fast_app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200,
                    "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    with caplog.at_level(logging.INFO, logger="src.gateway.request_timing"):
        _run_timing_app(fast_app, path="/v1/health")
    assert "evt=request.slow" not in caplog.text


def test_timing_middleware_installed_outermost_and_dump_tail_covers_stack():
    main_src = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")
    assert "RequestTimingMiddleware" in main_src
    # 最后注册 = 最外层：到达日志必须在限流等内层中间件之前落盘，
    # 内层卡死时日志里才有「哪个请求进来了没出去」。
    assert main_src.index("RequestTimingMiddleware") > main_src.index(
        "OverloadGuardMiddleware, max_in_flight")
    ps1 = (ROOT / "scripts/acceptance/install_lifecycle_e2e.ps1").read_text(
        encoding="utf-8")
    # watchdog 全线程栈约 232 行，旧 -Tail 120 把忙线程段截掉。
    assert "-Tail 800" in ps1
