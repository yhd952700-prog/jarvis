"""Semaphore-check guard: counting shapes fail closed, never ride/crash."""
import math
import threading

import pytest

from src.gateway.export_pool import ExportPool, ExportPoolFull
from src.kernels.identity._accounts import AccountError, AttemptLimiter
from src.security.platform20 import TieredRateLimiter


def test_export_pool_config_shapes_rejected():
    for kw in (
        {"max_workers": True}, {"max_workers": 1.5},
        {"max_workers": "2"}, {"max_workers": math.nan},
        {"max_workers": 10 ** 9}, {"max_workers": 0},
        {"max_queue": math.nan}, {"max_queue": 1.5},
        {"max_queue": True}, {"max_queue": -1},
        {"max_tasks_per_thread": math.inf},
        {"max_tasks_per_thread": "x"},
        {"max_tasks_per_thread": 0},
    ):
        with pytest.raises(ValueError):
            ExportPool(**kw)


def test_export_pool_queue_bound_and_mutation():
    gate = threading.Event()
    pool = ExportPool(max_workers=1, max_queue=1)
    try:
        pool.submit(lambda: gate.wait(5))
        pool.submit(lambda: 1)
        with pytest.raises(ExportPoolFull):
            pool.submit(lambda: 2)
        pool._max_queue = math.nan  # mutated bound must not unbound queue
        with pytest.raises((ExportPoolFull, ValueError)):
            pool.submit(lambda: 3)
    finally:
        gate.set()
        pool.shutdown(wait=False)


def test_export_pool_run_timeout_and_callable():
    pool = ExportPool(max_workers=1)
    try:
        assert pool.run(lambda: 7, timeout=5) == 7
        for bad in ("x", math.nan, math.inf, -1, 0, True, []):
            with pytest.raises(ValueError):
                pool.run(lambda: 7, timeout=bad)
        with pytest.raises(ValueError):
            pool.submit("not-callable")
    finally:
        pool.shutdown(wait=False)


def test_attempt_limiter_garbage_fail_closed():
    limiter = AttemptLimiter()
    for limit, window in (
        (math.nan, 60), (True, 60), ("3", 60), (0, 60), (-1, 60),
        (10 ** 9, 60), (3, math.nan), (3, math.inf), (3, "60"),
        (3, 0), (3, -5),
    ):
        with pytest.raises(AccountError):
            limiter.check("k", limit=limit, window=window)
    for key in (["x"], None, 123, "", "  "):
        with pytest.raises(AccountError):
            limiter.check(key, limit=3, window=60)
        limiter.register(key)  # no crash, no bypass bucket
        limiter.reset(key)


def test_attempt_limiter_bounded_and_real_limit():
    limiter = AttemptLimiter()
    for _ in range(3):
        limiter.check("k", limit=3, window=60)
        limiter.register("k")
    with pytest.raises(AccountError):
        limiter.check("k", limit=3, window=60)
    limiter.reset("k")
    limiter.check("k", limit=3, window=60)
    for _ in range(20000):
        limiter.register("hot")
    assert len(limiter._events["hot"]) <= 10000
    # garbage stored rows do not crash or count
    limiter._events["g"] = ["x", None, math.nan, object()]
    limiter.check("g", limit=3, window=60)


def test_tiered_limiter_config_and_scope_shapes():
    for tiers in (
        "x", [], {"t": "x"},
        {"t": {"limit": True, "window": 60}},
        {"t": {"limit": 3, "window": True}},
        {"t": {"limit": 10 ** 9, "window": 60}},
        {"t": {"limit": 3, "window": math.nan}},
    ):
        limiter = TieredRateLimiter(tiers)
        assert limiter.check("s", "b", "t", "tool")["allowed"] is False
    limiter = TieredRateLimiter({"t": {"limit": 2, "window": 60}})
    assert limiter.check("s", "b", "t", "tool")["allowed"] is True
    for args in (
        (["s"], "b", "t", "tool"), ("s", "b", "t", ["tool"]),
        ("s", "b", ["t"], "tool"), ("s", "b", "t", ""),
        ("", "b", "t", "tool"), ("s\nx", "b", "t", "tool"),
    ):
        assert limiter.check(*args)["allowed"] is False


def test_tiered_limiter_mutation_and_false_string():
    tiers = {"t": {"limit": 1, "window": 60}}
    limiter = TieredRateLimiter(tiers)
    tiers["t"]["limit"] = 10 ** 9  # external mutation must not widen
    assert limiter.check("s", "b", "t", "tool")["allowed"] is True
    assert limiter.check("s", "b", "t", "tool")["allowed"] is False

    class Fake:
        allowed = "false"

    limiter._limiter = type("L", (), {"check": lambda s, *a: Fake()})()
    assert limiter.check("s2", "b", "t", "tool")["allowed"] is False
