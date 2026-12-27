"""Backoff-check guards 2026-12-27: residual backoff shapes fail-closed."""
import math
from types import SimpleNamespace


def test_scheduler_retry_delay_garbage_never_crashes_or_caps():
    from src.tasks.local_scheduler import LocalScheduler
    f = LocalScheduler._retry_delay_seconds
    assert f(backoff_seconds=2, backoff_multiplier=2,
             max_backoff_seconds=300, attempt=3) == 8.0
    # tampered stock row values: garbage reads defaults, never crash
    assert f(backoff_seconds="x", backoff_multiplier=None,
             max_backoff_seconds=[300], attempt="x") == 2.0
    assert f(backoff_seconds=True, backoff_multiplier="false",
             max_backoff_seconds=float("nan"), attempt=True) == 2.0
    # negative base is garbage, not a reason to jump to the cap
    assert f(backoff_seconds=-5, backoff_multiplier=2,
             max_backoff_seconds=300, attempt=3) == 8.0
    # huge finite cap is bounded so retry_at timedelta cannot overflow
    d = f(backoff_seconds=1e308, backoff_multiplier=1e308,
          max_backoff_seconds=1e308, attempt=10**9)
    assert math.isfinite(d) and d <= 366 * 86400


def test_scheduler_enqueue_backoff_bounded(tmp_path):
    from src.tasks.local_scheduler import LocalScheduler
    sched = LocalScheduler(str(tmp_path / "s.db"), audit_sink=lambda *a: None)
    job_id = sched.enqueue("job", backoff_seconds=1e308,
                           backoff_multiplier=1e308,
                           max_backoff_seconds=1e308)
    row = sched._conn.execute(
        "SELECT backoff_seconds, backoff_multiplier, max_backoff_seconds"
        " FROM local_jobs WHERE id=?", (job_id,)).fetchone()
    assert row[0] <= 366 * 86400 and row[2] <= 366 * 86400
    assert row[1] <= 1000


def test_retry_after_header_garbage_ignored():
    from src.ai.providers import _retry_after_seconds
    assert _retry_after_seconds({"retry-after": "5"}) == 5.0
    assert _retry_after_seconds({"retry-after": "nan"}) is None
    assert _retry_after_seconds({"retry-after": "inf"}) is None
    assert _retry_after_seconds({"retry-after": float("nan")}) is None
    assert _retry_after_seconds({"retry-after": ["5"]}) is None
    assert _retry_after_seconds({"retry-after": True}) is None
    assert _retry_after_seconds({"retry-after": "1e308"}) == 60.0


def test_provider_retry_delay_attempt_garbage():
    from src.ai.providers import BaseProvider
    class P(BaseProvider):
        def generate(self, prompt, **kwargs):
            return "ok"
    p = P("n", "m")
    exc = SimpleNamespace(retry_after=None)
    for attempt in ("x", None, True, -5, 10**9, [1]):
        d = p._retry_delay(exc, attempt)
        assert math.isfinite(d) and 0 <= d <= 60
    p.retry_base_delay = "x"  # tampered attribute
    assert 0 <= p._retry_delay(exc, 1) <= 60


def test_coordination_backoff_sleep_attempt_garbage(monkeypatch):
    from src.distribution import coordination as c
    slept = []
    monkeypatch.setattr(c.time, "sleep", slept.append)
    for attempt in (10000, -5, True, "x", None, [1]):
        c._backoff_sleep(attempt)
    assert all(math.isfinite(s) and 0 <= s <= 0.1 for s in slept)
