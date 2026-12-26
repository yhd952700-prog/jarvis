"""Retry/backoff sweep 2026-12-26: bounded, finite, overflow-safe."""
import math
import time
from types import SimpleNamespace

import pytest


def test_resilience_retry_config_bounded_finite():
    from src.resilience.retry import BackoffStrategy, Retry

    r = Retry(max_retries=10**9, base_delay=float("nan"),
              max_delay=float("inf"), jitter=True,
              jitter_factor=float("nan"),
              backoff_strategy=BackoffStrategy.FIBONACCI)
    assert r._config.max_retries <= 100
    assert math.isfinite(r._config.base_delay) and r._config.base_delay >= 0
    assert math.isfinite(r._config.max_delay) and r._config.max_delay >= 0
    assert 0 <= r._config.jitter_factor <= 1
    assert math.isfinite(r._calculate_delay(50))
    r2 = Retry(max_retries=3, base_delay=-5, max_delay=-1)
    assert r2._calculate_delay(0) >= 0


def test_a2b_reliable_operation_bounded_and_timeout_returns(monkeypatch):
    from src.gateway import a2b

    monkeypatch.setattr(a2b, "_log_operation", lambda *a: None)
    sleeps = []
    calls = [0]

    def fail():
        calls[0] += 1
        raise RuntimeError("boom")

    out = a2b.run_reliable_operation(
        "x", "y", fail, max_attempts=10**6,
        backoff_base_seconds=float("inf"), sleep=sleeps.append)
    assert out["ok"] is False
    assert calls[0] <= 5
    assert sleeps and all(math.isfinite(s) and 0 <= s <= 60 for s in sleeps)

    def slow():
        time.sleep(2)
        return "late"

    start = time.monotonic()
    out = a2b.run_reliable_operation(
        "x", "y", slow, max_attempts=1, timeout_seconds=0.05,
        retry_on_timeout=False, sleep=lambda s: None)
    assert out["ok"] is False
    assert time.monotonic() - start < 1.0


def test_provider_retry_delay_capped_and_config_sanitized():
    from src.ai.providers import BaseProvider

    class P(BaseProvider):
        def generate(self, prompt, **kwargs):
            return "ok"

    p = P("n", "m", max_retries=10**6, retry_base_delay=float("inf"))
    assert p.max_retries <= 10
    assert math.isfinite(p.retry_base_delay)
    exc = SimpleNamespace(retry_after=float("nan"))
    assert 0 <= p._retry_delay(exc, 50) <= 60
    p2 = P("n", "m", max_retries=-3, retry_base_delay=-2)
    assert p2.max_retries >= 0
    assert p2._retry_delay(SimpleNamespace(retry_after=None), 3) >= 0


def test_base_adapter_rate_limit_retry_bounded_finite(monkeypatch):
    from src.integrations.base_adapter import (
        BaseIntegrationAdapter, IntegrationConfig, RateLimitError)

    assert RateLimitError("x", retry_after=float("nan")).retry_after == 0
    assert RateLimitError("x", retry_after=float("inf")).retry_after <= 3600
    assert RateLimitError("x", retry_after=-5).retry_after == 0

    class A(BaseIntegrationAdapter):
        def connect(self):
            return True

        def get_status(self):
            return None

    cfg = IntegrationConfig(name="t", base_url="https://example.com",
                            max_retries=10**6)
    a = A(cfg)
    sleeps = []
    monkeypatch.setattr(
        "src.integrations.base_adapter.time.sleep", sleeps.append)
    calls = [0]

    def call():
        calls[0] += 1
        raise RateLimitError("slow", retry_after=float("nan"))

    with pytest.raises(RateLimitError):
        a._call_with_rate_limit_retry(call)
    assert calls[0] <= 11
    assert all(math.isfinite(s) and 0 <= s <= 60 for s in sleeps)


def test_webhook_deliver_backoff_and_attempt_cap(tmp_path, monkeypatch):
    from src.gateway.be_suggest_c import WebhookDeliveryStore

    store = WebhookDeliveryStore(tmp_path / "wh.db")
    did = store.enqueue("https://example.com/hook", {"a": 1})
    sleeps = []
    monkeypatch.setattr("time.sleep", sleeps.append)
    calls = [0]

    def fail(url, content, headers):
        calls[0] += 1
        return SimpleNamespace(
            status_code=429, headers={"Retry-After": "2"})

    out = store.deliver(did, sender=fail, max_attempts=10**6)
    assert out["status"] == "dead"
    assert calls[0] <= 10
    assert sleeps and all(0 < s <= 60 for s in sleeps)
    assert max(sleeps) >= 2  # Retry-After honoured


def test_local_scheduler_backoff_finite_and_overflow_safe(tmp_path):
    from src.tasks.local_scheduler import LocalScheduler

    sched = LocalScheduler(str(tmp_path / "s.db"),
                           audit_sink=lambda *a: None)
    with pytest.raises(ValueError):
        sched.enqueue("job", backoff_seconds=float("nan"))
    with pytest.raises(ValueError):
        sched.enqueue("job", backoff_multiplier=float("inf"))
    with pytest.raises(ValueError):
        sched.enqueue("job", max_attempts=10**9)
    # Overflow-safe delay computation even for extreme stored values.
    delay = sched._retry_delay_seconds(
        backoff_seconds=1e308, backoff_multiplier=1e308,
        max_backoff_seconds=300.0, attempt=5)
    assert delay == 300.0
    sched.close()


def test_worker_next_delay_overflow_safe_and_finite():
    from src.workers.process_supervisor import next_delay_seconds

    assert next_delay_seconds(
        100, base=1e308, multiplier=1e308, max_delay=300.0) == 300.0
    with pytest.raises(ValueError):
        next_delay_seconds(1, base=float("nan"))
    with pytest.raises(ValueError):
        next_delay_seconds(1, multiplier=float("inf"))


def test_signal_reconnect_backoff_validates():
    from src.kernels.event.signal_envelope import (
        SignalRejected, reconnect_backoff_ms)

    with pytest.raises(SignalRejected):
        reconnect_backoff_ms(1, base_ms=-500)
    with pytest.raises(SignalRejected):
        reconnect_backoff_ms(1, cap_ms=-1)
    with pytest.raises(SignalRejected):
        reconnect_backoff_ms(1, jitter=float("nan"))


def test_workflow_retry_config_malformed_no_crash():
    from src.workflow.engine import _retry_policy

    assert _retry_policy({"max_attempts": "abc",
                          "backoff_seconds": "x"}) == (1, 0)
    assert _retry_policy({"max_attempts": float("inf"),
                          "backoff_seconds": float("nan")}) == (5, 0)
    assert _retry_policy({"max_attempts": 2,
                          "backoff_seconds": 3}) == (2, 3)
