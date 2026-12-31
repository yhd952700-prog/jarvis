"""Route J fault expansion v10: metrics concurrency exactness and
post-timeout registry recovery. k6/model NOT_VERIFIED until Actions/live key.
"""
from __future__ import annotations

import threading
import time

from src.reliability.metrics import Counter, Gauge, Histogram


def _run_threads(fn, n=8):
    threads = [threading.Thread(target=fn) for _ in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert all(not t.is_alive() for t in threads)


def test_counter_concurrent_increments_exact():
    counter = Counter("v10_concurrent_total", "probe")
    _run_threads(lambda: [counter.inc() for _ in range(500)])
    assert counter.sample() == 4000.0


def test_gauge_concurrent_inc_dec_nets_zero():
    gauge = Gauge("v10_gauge")
    def work():
        for _ in range(250):
            gauge.inc()
            gauge.dec()
    _run_threads(work)
    assert gauge.sample() == 0.0


def test_histogram_concurrent_observe_count_exact():
    hist = Histogram("v10_hist", buckets=(0.1, 0.5, 1.0))
    _run_threads(lambda: [hist.observe(0.2) for _ in range(125)], n=4)
    lines = hist._prom_lines()
    assert "v10_hist_count 500.0" in lines


def test_registry_usable_immediately_after_tool_timeout():
    from src.ai.tool_registry import Tool, ToolRegistry, ToolRouter
    reg = ToolRegistry(timeout_seconds=0.3)
    reg.register(Tool(tool_id="slow", name="slow", version="1",
                      description="t", capability="cap.slow",
                      schema={"type": "object", "properties": {}},
                      fn=lambda: time.sleep(2), permission="workspace.read"))
    assert reg.validate("slow") and reg.approve("slow") and reg.activate("slow")
    router = ToolRouter(reg)
    start = time.monotonic()
    assert not router.execute("cap.slow", {}).success
    assert time.monotonic() - start < 5.0
    reg.register(Tool(tool_id="fast", name="fast", version="1",
                      description="t", capability="cap.fast",
                      schema={"type": "object", "properties": {}},
                      fn=lambda: "ok", permission="workspace.read"))
    assert reg.validate("fast") and reg.approve("fast") and reg.activate("fast")
    assert router.execute("cap.fast", {}).success
