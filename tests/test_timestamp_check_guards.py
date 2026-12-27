"""timestamp-check 2026-12-27 guards.

Probes before fix: env threshold garbage crashed import, inf
disabled the clock-jump guard, nan/negative never re-anchored;
epoch render helpers raised OverflowError on inf/huge and read
bool as 1970; several epoch_or_none copies crashed on huge int.
"""
import math
import os
import subprocess
import sys


def test_env_threshold_garbage_never_crashes_or_disables_guard():
    code = (
        "from src._time import CLOCK_JUMP_THRESHOLD_SECONDS as t;"
        "print(t)"
    )
    for raw in ("abc", "inf", "-inf", "nan", "-5", "0", "1e308", ""):
        env = dict(os.environ, JARVIS_CLOCK_JUMP_THRESHOLD_SECONDS=raw)
        out = subprocess.run(
            [sys.executable, "-c", code], capture_output=True,
            text=True, env=env, timeout=60,
        )
        assert out.returncode == 0, (raw, out.stderr)
        value = float(out.stdout.strip())
        assert math.isfinite(value) and 0 < value <= 86400, raw
    env = dict(os.environ, JARVIS_CLOCK_JUMP_THRESHOLD_SECONDS="120")
    out = subprocess.run(
        [sys.executable, "-c", code], capture_output=True,
        text=True, env=env, timeout=60,
    )
    assert float(out.stdout.strip()) == 120.0


def test_epoch_local_text_garbage_reads_none():
    from src._time import epoch_local_text_or_none as f

    for bad in (True, False, float("inf"), float("-inf"), float("nan"),
                1e308, 10 ** 400, "inf", "1e308", [], {}, "junk"):
        assert f(bad) is None, repr(bad)
    assert f(0) is not None
    assert f("0") is not None


def test_epoch_or_none_copies_survive_huge_int():
    from src.common.capability_value import finite_epoch_or_none
    from src.common.cron_value import epoch_or_none as cron_epoch
    from src.common.expiry_value import epoch_or_none as expiry_epoch
    from src.common.journal_value import epoch_or_none as journal_epoch
    from src.common.pairing_value import epoch_or_none as pairing_epoch
    from src.common.policy_value import finite_number
    from src.common.retention_value import epoch_or_none as retention_epoch

    for f in (finite_epoch_or_none, cron_epoch, expiry_epoch,
              journal_epoch, pairing_epoch, finite_number,
              retention_epoch):
        assert f(10 ** 400) is None, f.__module__
        assert f(True) is None, f.__module__
        assert f(float("inf")) is None, f.__module__


def test_sync_iso_from_epoch_garbage_reads_empty():
    from src.sync.adapters import _iso_from_epoch as f

    for bad in (True, float("inf"), float("nan"), 1e308, 10 ** 400,
                [], {}, "junk", 0, None):
        assert f(bad) == "", repr(bad)
    assert f(1700000000).startswith("2023-")


def test_verification_iso_garbage_reads_none():
    from src.gateway.verification import _iso as f

    for bad in (True, float("inf"), float("nan"), 1e308, 10 ** 400,
                [], {}, "junk"):
        assert f(bad) is None, repr(bad)
    assert f(0) is not None
    assert f(None) is None


def test_last_activity_garbage_at_reads_none():
    from src.gateway.ai_management import AIStateManager

    class Emp:
        last_activity = {"description": "x", "outcome": "ok",
                         "at": float("inf")}

    view = AIStateManager._last_activity_view(Emp())
    assert view["at"] is None
    Emp.last_activity = {"description": "x", "outcome": "ok", "at": True}
    assert AIStateManager._last_activity_view(Emp())["at"] is None
    Emp.last_activity = {"description": "x", "outcome": "ok",
                         "at": 1700000000}
    assert AIStateManager._last_activity_view(Emp())["at"].startswith(
        "2023-")


def test_metrics_completed_day_huge_epoch_skipped():
    from src.common import metrics_registry as mr

    # completed-by-day is inside compute_metrics; a huge finite
    # completed_at_epoch must be skipped, never crash aggregation.
    # scenario_defaults/forecast need the dual engine, so stub the
    # presentation seams and keep the aggregation path real.
    orig_scenario = mr.scenario_defaults
    orig_forecast = mr.forecast_presentation
    mr.scenario_defaults = lambda *a, **k: {}
    mr.forecast_presentation = lambda *a, **k: {}
    try:
        out = mr.compute_metrics(
            tasks=[{"status": "completed",
                    "completed_at_epoch": 1e308,
                    "created_at_epoch": 1700000000.0}],
            events=[],
        )
    finally:
        mr.scenario_defaults = orig_scenario
        mr.forecast_presentation = orig_forecast
    assert isinstance(out, dict)
