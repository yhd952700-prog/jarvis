"""Gauge-check guards (20261227): residual gauge shapes fail-closed."""
import pytest

from src.reliability.metrics import Gauge, MetricRegistry
from src.reliability import audit_metrics
from src.observability import metrics as om


def test_gauge_negative_delta_rejected():
    g = Gauge("guard_gauge_delta", "d")
    g.set(10)
    with pytest.raises(ValueError):
        g.inc(-3)
    with pytest.raises(ValueError):
        g.dec(-5)
    assert g.sample() == 10


def test_gauge_overflow_never_inf():
    g = Gauge("guard_gauge_overflow", "d")
    g.set(1e308)
    with pytest.raises(ValueError):
        g.inc(1e308)
    assert g.sample() == 1e308
    g.set(-1e308)
    with pytest.raises(ValueError):
        g.dec(1e308)
    assert g.sample() == -1e308


def test_gauge_garbage_error_no_repr():
    g = Gauge("guard_gauge_repr", "d")
    with pytest.raises(ValueError) as exc:
        g.set({"secret": "S3CR3T"})
    assert "S3CR3T" not in str(exc.value)
    with pytest.raises(ValueError) as exc2:
        Gauge({"secret": "S3CR3T"}, "d")
    assert "S3CR3T" not in str(exc2.value)


def test_active_requests_never_negative():
    t = om.TrackProviderRequest("guardprov", "mod")
    t.__exit__(None, None, None)
    assert om.provider_active_requests.labels(
        provider="guardprov")._value.get() == 0
    t2 = om.TrackProviderRequest("guardprov2", "mod")
    t2.__enter__()
    t2.provider = "guardother"
    t2.__exit__(None, None, None)
    t2.__exit__(None, None, None)
    assert om.provider_active_requests.labels(
        provider="guardprov2")._value.get() == 0
    assert om.provider_active_requests.labels(
        provider="guardother")._value.get() == 0


def test_track_tampered_start_no_crash():
    t = om.TrackProviderRequest("guardprov3", "mod")
    t.__enter__()
    t.start_time = {"secret": "X"}
    t.__exit__(None, None, None)  # must not raise
    assert om.provider_active_requests.labels(
        provider="guardprov3")._value.get() == 0


def test_checkpointer_status_never_raises(monkeypatch):
    class Boom:
        def set(self, v):
            raise RuntimeError("secret boom")
    monkeypatch.setattr(audit_metrics, "audit_checkpointer_status", Boom())
    audit_metrics.set_checkpointer_status("ok")  # documented never raises
    audit_metrics.set_checkpointer_status({"secret": 1})


def test_registry_tampered_collect_no_crash():
    reg = MetricRegistry()
    reg.register(Gauge("guard_gauge_reg", "d"))
    reg._metrics[123] = {"secret": "X"}
    reg._metrics["bad"] = object()
    text = reg.collect_text()
    assert "guard_gauge_reg" in text
    assert "S3CR3T" not in text
