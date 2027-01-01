"""Route I v8 + J v22: tool-schema constraints, rate limit, bulkhead.

Probed 2026-12-31 before writing; real gap found and fixed:

- I: validate_tool_inputs ignored declared JSON-Schema bounds
  (minimum/maximum/maxLength/pattern/minItems...) although real
  tool schemas declare them (kernel_tools query maxLength 2000,
  plugin_tools speed 0.5-2.0), so out-of-bound agent arguments
  reached the tool fn. Fix enforces numeric/string/array
  constraints incl. array items; invalid constraint declarations
  and catastrophic patterns are schema errors, fail-closed.
- J: rate-limiter burst exactness under 50-thread contention,
  bounded acquire timeout, bulkhead queue-timeout waiter never
  runs, reset keeps holders, reentrant call rejects bounded,
  BaseException releases the slot. LLM tool-choice and garak
  remain NOT_VERIFIED (no real model connected).
"""
from __future__ import annotations

import threading
import time

import pytest

from src.ai.tool_registry import validate_tool_inputs as v


def _schema(spec):
    return {"type": "object", "properties": {"x": spec}}


@pytest.mark.parametrize(("spec", "value"), [
    ({"type": "number", "minimum": 5}, 1),
    ({"type": "number", "maximum": 5}, 9),
    ({"type": "number", "exclusiveMinimum": 5}, 5),
    ({"type": "number", "exclusiveMaximum": 5}, 5),
    ({"type": "number", "multipleOf": 3}, 7),
    ({"type": "string", "maxLength": 3}, "toolong"),
    ({"type": "string", "minLength": 3}, "ab"),
    ({"type": "string", "pattern": "^[a-z]+$"}, "ABC123"),
    ({"type": "array", "minItems": 2}, ["a"]),
    ({"type": "array", "maxItems": 1}, ["a", "b"]),
    ({"type": "array", "uniqueItems": True}, ["a", "a"]),
])
def test_declared_constraints_enforced(spec, value):
    assert v(_schema(spec), {"x": value}), (spec, value)


@pytest.mark.parametrize(("spec", "value"), [
    ({"type": "number", "minimum": 0.5, "maximum": 2.0}, 1.0),
    ({"type": "string", "maxLength": 2000}, "q" * 2000),
    ({"type": "string", "pattern": "^[a-z]+$"}, "abc"),
    ({"type": "array", "minItems": 1, "uniqueItems": True}, ["a", "b"]),
    ({"type": "number", "multipleOf": 0.5}, 1.5),
])
def test_in_bound_values_pass(spec, value):
    assert v(_schema(spec), {"x": value}) == []


def test_item_constraints_enforced():
    schema = _schema({"type": "array", "items": {
        "type": "number", "minimum": 10}})
    assert v(schema, {"x": [10, 3]})
    assert v(schema, {"x": [10, 30]}) == []


@pytest.mark.parametrize("spec", [
    {"type": "number", "minimum": "five"},
    {"type": "string", "maxLength": -1},
    {"type": "string", "pattern": "(a+)+$"},
    {"type": "string", "pattern": "[unclosed"},
    {"type": "number", "multipleOf": 0},
])
def test_invalid_constraint_declaration_fails_closed(spec):
    assert v(_schema(spec), {"x": 1 if "number" in str(spec) else "a"})


def test_rate_limiter_burst_exact_under_contention():
    from src.resilience.rate_limiter import TokenBucketRateLimiter

    limiter = TokenBucketRateLimiter(
        rate=1, burst_capacity=10, name="v22-burst")
    results = []
    threads = [threading.Thread(
        target=lambda: results.append(limiter.try_acquire()))
        for _ in range(50)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sum(1 for r in results if r) == 10
    metrics = limiter.metrics.to_dict()
    assert metrics["allowed_requests"] == 10
    assert metrics["rejected_requests"] == 40


def test_rate_limiter_acquire_timeout_bounded():
    from src.resilience.rate_limiter import TokenBucketRateLimiter

    limiter = TokenBucketRateLimiter(
        rate=0.1, burst_capacity=1, name="v22-timeout")
    assert limiter.try_acquire()
    start = time.monotonic()
    assert limiter.acquire(timeout=0.3) is False
    assert time.monotonic() - start < 2.0


def test_bulkhead_queue_timeout_waiter_never_runs():
    from src.resilience.bulkhead import Bulkhead, BulkheadFullError

    bulk = Bulkhead(max_concurrent=1, max_queue_size=5,
                    queue_timeout=0.2, name="v22-queue")
    holder = threading.Thread(
        target=lambda: bulk.call(lambda: time.sleep(1.0)))
    holder.start()
    time.sleep(0.1)
    ran = []
    with pytest.raises(BulkheadFullError):
        bulk.call(lambda: ran.append(1))
    assert ran == []
    holder.join()
    assert bulk.active_count == 0
    assert bulk.call(lambda: "ok") == "ok"


def test_bulkhead_reset_keeps_holders_and_reentrant_bounded():
    from src.resilience.bulkhead import Bulkhead, BulkheadFullError

    bulk = Bulkhead(max_concurrent=1, max_queue_size=1,
                    queue_timeout=0.2, name="v22-reset")
    started = threading.Event()
    done = []

    def slow():
        started.set()
        time.sleep(0.8)
        return "slow"

    holder = threading.Thread(
        target=lambda: done.append(bulk.call(slow)))
    holder.start()
    assert started.wait(2)
    bulk.reset()
    assert bulk.active_count == 1  # holder keeps its slot
    with pytest.raises(BulkheadFullError):
        bulk.call(lambda: "second")
    holder.join()
    assert done == ["slow"]

    reentrant = Bulkhead(max_concurrent=1, max_queue_size=1,
                         queue_timeout=0.3, name="v22-reentrant")

    def outer():
        with pytest.raises(BulkheadFullError):
            reentrant.call(lambda: "inner")
        return "outer-ok"

    assert reentrant.call(outer) == "outer-ok"
    assert reentrant.active_count == 0


def test_bulkhead_base_exception_releases_slot():
    from src.resilience.bulkhead import Bulkhead

    bulk = Bulkhead(max_concurrent=1, max_queue_size=1,
                    queue_timeout=0.2, name="v22-base")

    def boom():
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        bulk.call(boom)
    assert bulk.active_count == 0
    assert bulk.call(lambda: "ok") == "ok"
