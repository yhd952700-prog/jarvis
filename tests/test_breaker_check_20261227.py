"""breaker-check guards: residual breaker shapes fail closed."""
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common.circuit_breaking import BreakerCore, BreakerUnavailable


def _core(state="open", opened_at=None, reset_timeout=30.0,
          fail_counter=0, success_counter=0):
    core = object.__new__(BreakerCore)
    core._lock = threading.RLock()
    core._cb = SimpleNamespace(
        current_state=state, fail_counter=fail_counter,
        success_counter=success_counter,
        half_open=lambda: setattr(core._cb, "current_state", "half-open"))
    core._opened_at = opened_at
    core.reset_timeout = reset_timeout
    core.name = "probe"
    return core


def test_unavailable_message_never_echoes_garbage_name():
    for bad in (["x", "secret"], {"k": "secret"}, "a\nb", "x" * 300000, None):
        err = BreakerUnavailable(bad)
        assert "secret" not in str(err)
        assert len(str(err)) < 200
        assert err.name == "circuit_breaker"


def test_unknown_state_fails_closed_not_executable():
    for bad in ({"k": "secret"}, "garbage-state", "x" * 100000, None, 42):
        core = _core(state=bad)
        assert core.state == "open"
        assert core.can_execute() is False


def test_tampered_timing_and_counters_do_not_crash_or_coerce():
    core = _core(state="open", opened_at="x", reset_timeout="y",
                 fail_counter=True, success_counter=None)
    assert core.state == "open"
    assert core.fail_counter == 0
    assert core.success_counter == 0
    core2 = _core(fail_counter=float("nan"), success_counter="7")
    assert core2.fail_counter == 0
    assert core2.success_counter == 0


