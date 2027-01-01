"""I/J v57: temporal graph operation admission cap.

Probe before the fix: ``TemporalFactGraph._run`` submitted every
operation to the dedicated loop with no admission bound, and the
caller timeout only abandoned the wait -- 6 timed-out calls against
a hung backend left 6 coroutines still running, accumulating
without limit, each later writing/recalling against the driver
concurrently.  Admission is now a process-wide slot count
(``JARVIS_GRAPH_MAX_IN_FLIGHT``, default 16, clamp [1, 1024],
garbage falls back): full fails fast retryable ``graph_busy``
without touching the backend, a slot is released only when the
operation future truly ends, and ``close()`` cancels in-flight
operations instead of stopping the loop under them (which held
their slots forever).
"""
import asyncio
import threading
import time

import pytest

from src.kernels.memory import graph as graph_module
from src.kernels.memory.graph import (
    GraphBackendUnavailableError,
    GraphBusyError,
    TemporalFactGraph,
)


def _wait_slots_free(deadline=5.0):
    end = time.time() + deadline
    while time.time() < end:
        if graph_module._graph_inflight_count == 0:
            return True
        time.sleep(0.01)
    return graph_module._graph_inflight_count == 0


def _hung_coro(release, started):
    async def hung():
        started.append(1)
        while not release.is_set():
            await asyncio.sleep(0.01)
        return "done"

    return hung()


def test_timed_out_operations_hold_slots_until_they_truly_end(monkeypatch):
    monkeypatch.setenv("JARVIS_GRAPH_MAX_IN_FLIGHT", "2")
    monkeypatch.setattr(graph_module, "_OP_TIMEOUT_SECONDS", 0.05)
    assert _wait_slots_free()
    graph = TemporalFactGraph(":memory:")
    release = threading.Event()
    started = []
    try:
        for _ in range(2):
            with pytest.raises(TimeoutError):
                graph._run(_hung_coro(release, started))
        # Both slots are held by the still-running timed-out
        # operations: the next call fails fast, retryable, and its
        # coroutine never starts.
        with pytest.raises(GraphBusyError) as excinfo:
            graph._run(_hung_coro(release, started))
        assert excinfo.value.retryable is True
        assert excinfo.value.code == "graph_busy"
        assert isinstance(excinfo.value, GraphBackendUnavailableError)
        time.sleep(0.1)
        assert len(started) == 2
    finally:
        release.set()
        graph.close()
    # Operations truly end -> slots free -> operations run again.
    assert _wait_slots_free()

    async def fast():
        return 7

    monkeypatch.setattr(graph_module, "_OP_TIMEOUT_SECONDS", 5.0)
    graph2 = TemporalFactGraph(":memory:")
    try:
        assert graph2._run(fast()) == 7
    finally:
        graph2.close()
    assert _wait_slots_free()


def test_close_cancels_inflight_and_frees_slot(monkeypatch):
    monkeypatch.setenv("JARVIS_GRAPH_MAX_IN_FLIGHT", "1")
    monkeypatch.setattr(graph_module, "_OP_TIMEOUT_SECONDS", 0.05)
    assert _wait_slots_free()
    graph = TemporalFactGraph(":memory:")
    release = threading.Event()
    started = []
    with pytest.raises(TimeoutError):
        graph._run(_hung_coro(release, started))
    # Slot held by the timed-out operation; close() cancels it
    # instead of stopping the loop under it.
    graph.close()
    assert _wait_slots_free()
    release.set()

    monkeypatch.setattr(graph_module, "_OP_TIMEOUT_SECONDS", 5.0)

    async def fast():
        return "again"

    try:
        assert graph._run(fast()) == "again"
    finally:
        graph.close()
    assert _wait_slots_free()


def test_operation_exception_propagates_and_frees_slot(monkeypatch):
    monkeypatch.setenv("JARVIS_GRAPH_MAX_IN_FLIGHT", "1")
    assert _wait_slots_free()
    graph = TemporalFactGraph(":memory:")

    async def boom():
        raise ValueError("backend exploded")

    try:
        with pytest.raises(ValueError, match="backend exploded"):
            graph._run(boom())
        assert _wait_slots_free()
    finally:
        graph.close()


def test_max_in_flight_env_clamp_and_garbage(monkeypatch):
    monkeypatch.delenv("JARVIS_GRAPH_MAX_IN_FLIGHT", raising=False)
    assert graph_module._graph_max_in_flight() == 16
    monkeypatch.setenv("JARVIS_GRAPH_MAX_IN_FLIGHT", "garbage")
    assert graph_module._graph_max_in_flight() == 16
    monkeypatch.setenv("JARVIS_GRAPH_MAX_IN_FLIGHT", "0")
    assert graph_module._graph_max_in_flight() == 1
    monkeypatch.setenv("JARVIS_GRAPH_MAX_IN_FLIGHT", "99999")
    assert graph_module._graph_max_in_flight() == 1024
    monkeypatch.setenv("JARVIS_GRAPH_MAX_IN_FLIGHT", "3")
    assert graph_module._graph_max_in_flight() == 3
