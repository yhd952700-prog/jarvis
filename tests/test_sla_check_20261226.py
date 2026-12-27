"""sla-check 20261226: SLA period/model/violation residual shapes.

latency-check judged SLA direction and garbage config values; this
batch judges the evaluation window itself: period was ignored (stale
and future samples counted as current), append order beat timestamp
order, a foreign model's SLA evaluated on this monitor, empty-metric
SLAs were accepted, every evaluate() appended another violation for
the same breach (unbounded), re-adding an id erased violation
history, and tampered containers crashed evaluate.
"""
from datetime import datetime, timedelta, timezone

import pytest

from src.mlops.monitoring import ModelMonitor, SLAConfig

NOW = datetime.now(timezone.utc)


def _monitor_with(sla, samples):
    m = ModelMonitor("model-1")
    for value, ts in samples:
        m.record_metric(sla.metric, value, timestamp=ts)
    m.add_sla(sla)
    return m


def test_period_window_excludes_stale_and_future():
    sla = SLAConfig(sla_id="s", metric="accuracy", target=0.8,
                    threshold=0.7, period=3600)
    m = _monitor_with(sla, [
        (0.99, (NOW - timedelta(days=30)).isoformat()),   # stale
    ])
    # stored future row (record_metric itself rejects future stamps)
    m._metric_history["accuracy"].append(
        ((NOW + timedelta(days=365)).isoformat(), 0.99))
    r = m.evaluate_sla("s")
    assert r.status == "no_data" and r.compliance_ratio == 0.0
    m.record_metric("accuracy", 0.9, timestamp=NOW.isoformat())
    r = m.evaluate_sla("s")
    assert r.status == "met" and r.current_value == 0.9
    assert r.compliance_ratio == 1.0  # stale/future not in denominator


def test_current_is_latest_by_timestamp_not_append_order():
    sla = SLAConfig(sla_id="s", metric="accuracy", target=0.8,
                    threshold=0.7, period=86400)
    m = _monitor_with(sla, [
        (0.99, NOW.isoformat()),
        (0.1, (NOW - timedelta(hours=1)).isoformat()),
    ])
    r = m.evaluate_sla("s")
    assert r.current_value == 0.99 and r.status == "met"


def test_record_metric_rejects_garbage_and_future_timestamps():
    m = ModelMonitor("model-1")
    with pytest.raises(ValueError):
        m.record_metric("accuracy", 0.9, timestamp="garbage-ts")
    with pytest.raises(ValueError):
        m.record_metric("accuracy", 0.9,
                        timestamp=(NOW + timedelta(days=1)).isoformat())
    assert "accuracy" not in m._metric_history  # nothing stored
    # container timestamp keeps latency-check contract: defaults to now
    m.record_metric("accuracy", 0.9, timestamp={"t": 1})
    assert isinstance(m._metric_history["accuracy"][0][0], str)
    # backfill within reason is allowed; window judged at evaluate
    m.record_metric("accuracy", 0.8,
                    timestamp=(NOW - timedelta(days=2)).isoformat())


def test_add_sla_rejects_empty_metric_and_foreign_model():
    m = ModelMonitor("model-1")
    with pytest.raises(ValueError):
        m.add_sla(SLAConfig(sla_id="a", metric="", target=0.8))
    with pytest.raises(ValueError):
        m.add_sla(SLAConfig(sla_id="b", model_id="OTHER",
                            metric="accuracy", target=0.8))
    m.add_sla(SLAConfig(sla_id="c", model_id="model-1",
                        metric="accuracy", target=0.8))
    m.add_sla(SLAConfig(sla_id="d", metric="accuracy", target=0.8))


def test_violation_recorded_once_per_breach_episode_and_capped():
    m = ModelMonitor("model-1")
    m.record_metric("accuracy", 0.1)
    m.add_sla(SLAConfig(sla_id="s", metric="accuracy", target=0.8,
                        threshold=0.7))
    for _ in range(5):
        assert m.evaluate_sla("s").status == "breached"
    assert len(m._sla_violations["s"]) == 1
    # re-adding the same id must not erase violation history
    m.add_sla(SLAConfig(sla_id="s", metric="accuracy", target=0.8,
                        threshold=0.7))
    assert len(m._sla_violations["s"]) == 1
    # recovery then a new breach is a new episode
    m.record_metric("accuracy", 0.99)
    assert m.evaluate_sla("s").status == "met"
    m.record_metric("accuracy", 0.1)
    assert m.evaluate_sla("s").status == "breached"
    assert len(m._sla_violations["s"]) == 2
    # tampered oversized violation list is capped on next append
    m.record_metric("accuracy", 0.99)
    m.evaluate_sla("s")
    m._sla_violations["s"] = ["x"] * 5000
    m.record_metric("accuracy", 0.1)
    m.evaluate_sla("s")
    assert len(m._sla_violations["s"]) <= 1000


def test_tampered_containers_fail_closed():
    m = ModelMonitor("model-1")
    m.add_sla(SLAConfig(sla_id="s", metric="accuracy", target=0.8))
    m._metric_history = []
    assert m.evaluate_sla("s").status == "no_data"
    m._slas = []
    assert m.evaluate_sla("s") is None
    m2 = ModelMonitor("model-1")
    m2._slas = {"s": ["not", "a", "config"]}
    assert m2.evaluate_sla("s") is None
    m3 = ModelMonitor("model-1")
    m3.record_metric("accuracy", 0.1)
    m3.add_sla(SLAConfig(sla_id="s", metric="accuracy", target=0.8,
                         threshold=0.7))
    m3._sla_violations = []
    assert m3.evaluate_sla("s").status == "breached"  # no crash
