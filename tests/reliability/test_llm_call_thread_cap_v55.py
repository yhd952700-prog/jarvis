"""I/J v55: model-call worker threads are bounded.

``generate_with_timeout`` spawned a fresh daemon thread per call
and a timeout only abandoned the wait, so repeated timeouts
against a hung provider accumulated hung threads without limit
(probe: 6 timed-out calls = 6 hung ``jarvis-llm-call`` threads).
Admission is now a process-wide slot count
(``JARVIS_LLM_MAX_IN_FLIGHT``, default 32, clamp [1, 1024],
garbage falls back): full fails fast retryable ``model_busy``
without touching the generator, and the slot frees only when
the worker thread truly ends.
"""
import threading
import time

import pytest

from src.ai import llm_support
from src.ai.llm_support import ModelUnavailable, generate_with_timeout


def _wait_slots_free(deadline=5.0):
    end = time.monotonic() + deadline
    while time.monotonic() < end:
        if llm_support._llm_inflight_count == 0:
            return
        time.sleep(0.02)
    raise AssertionError(f"slots never freed: {llm_support._llm_inflight_count}")


def test_timed_out_calls_cannot_accumulate_past_cap(monkeypatch):
    monkeypatch.setenv("JARVIS_LLM_MAX_IN_FLIGHT", "2")
    gate = threading.Event()
    started = []

    def hang(prompt):
        started.append(prompt)
        gate.wait(10)
        return "late"

    try:
        for _ in range(2):
            with pytest.raises(TimeoutError):
                generate_with_timeout(hang, "p", timeout=0.05)
        # Both slots still held by the hung workers: the next call
        # fails fast retryable and never touches the generator.
        with pytest.raises(ModelUnavailable) as excinfo:
            generate_with_timeout(hang, "p", timeout=0.05)
        assert excinfo.value.code == "model_busy"
        assert excinfo.value.retryable is True
        assert len(started) == 2
    finally:
        gate.set()
    _wait_slots_free()
    assert generate_with_timeout(lambda p: "ok", "p", timeout=5) == "ok"
    _wait_slots_free()


def test_concurrent_admission_is_capped(monkeypatch):
    monkeypatch.setenv("JARVIS_LLM_MAX_IN_FLIGHT", "3")
    gate = threading.Event()
    results = []

    def hang(prompt):
        gate.wait(10)
        return "late"

    def call():
        try:
            generate_with_timeout(hang, "p", timeout=5)
            results.append("ok")
        except ModelUnavailable as exc:
            results.append(exc.code)

    threads = [threading.Thread(target=call) for _ in range(10)]
    try:
        for t in threads:
            t.start()
        # 3 admitted (blocked on the gate), 7 rejected fast.
        end = time.monotonic() + 5
        while len(results) < 7 and time.monotonic() < end:
            time.sleep(0.02)
        assert results == ["model_busy"] * 7
        assert llm_support._llm_inflight_count == 3
    finally:
        gate.set()
    for t in threads:
        t.join(5)
    _wait_slots_free()


def test_slot_released_on_error_and_empty(monkeypatch):
    monkeypatch.setenv("JARVIS_LLM_MAX_IN_FLIGHT", "1")

    def boom(prompt):
        raise RuntimeError("provider down")

    with pytest.raises(RuntimeError, match="provider down"):
        generate_with_timeout(boom, "p", timeout=5)
    _wait_slots_free()
    with pytest.raises(ModelUnavailable):
        generate_with_timeout(lambda p: "  ", "p", timeout=5)
    _wait_slots_free()
    assert generate_with_timeout(lambda p: "ok", "p", timeout=5) == "ok"
    _wait_slots_free()


def test_cap_env_garbage_and_clamp(monkeypatch):
    monkeypatch.setenv("JARVIS_LLM_MAX_IN_FLIGHT", "garbage")
    assert llm_support._llm_max_in_flight() == 32
    monkeypatch.setenv("JARVIS_LLM_MAX_IN_FLIGHT", "0")
    assert llm_support._llm_max_in_flight() == 1
    monkeypatch.setenv("JARVIS_LLM_MAX_IN_FLIGHT", "99999")
    assert llm_support._llm_max_in_flight() == 1024
    monkeypatch.delenv("JARVIS_LLM_MAX_IN_FLIGHT")
    assert llm_support._llm_max_in_flight() == 32
