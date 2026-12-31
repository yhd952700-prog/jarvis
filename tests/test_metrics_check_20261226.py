"""metrics-check guards (20261226): garbage shapes never fake-green,
never ride into Prometheus labels, never poison a snapshot."""
import math

import pytest

from src.observability import metrics as m


def _text():
    return m.generate_metrics().decode("utf-8", "replace")


def test_false_string_never_reads_up_or_installed():
    m.set_provider_availability("mc-prov", "false")
    m.set_fence_installed("false")
    text = _text()
    assert 'provider_up{provider="mc-prov"} 0.0' in text
    assert "\njarvis_executor_fence_installed 0.0" in text
    m.set_provider_availability("mc-prov", True)
    m.set_fence_installed(True)
    text = _text()
    assert 'provider_up{provider="mc-prov"} 1.0' in text
    assert "\njarvis_executor_fence_installed 1.0" in text


def test_container_labels_and_garbage_numbers_never_ride_or_crash():
    m.track_provider_error({"token": "mc-secret"}, ["model"], "err")
    m.track_provider_request("mc-p2", "mc-m2", "ok", 0.1, prompt_tokens=-5)
    m.track_provider_request("mc-p3", "mc-m3", "ok", "bad", prompt_tokens="9",
                             completion_tokens=True)
    m.track_agent_task("mc-a1", "completed", float("nan"))
    m.track_agent_task("mc-a2", "completed", "1.5")
    m.track_coordination("mc-c1", "ok", failed="false")
    m.set_queue_depth("mc-q1", float("nan"))
    m.set_employee_agents({"x": 1}, 3)
    m.set_employee_success_rate("mc-e1", 250.0)
    text = _text()
    assert "mc-secret" not in text
    assert "{'x': 1}" not in text
    assert "nan" not in text.lower().split("agent_task_duration_seconds")[1][:400]
    assert 'agent_coordination_failures_total{coordination_type="mc-c1"}' not in text
    assert 'task_queue_depth{queue_name="mc-q1"}' not in text
    assert 'employee_kpi_success_rate{employee_name="mc-e1"} 100.0' in text


def test_collector_garbage_status_duration_probe_never_poison():
    c = m.MetricCollector()
    c.record_request(float("nan"), 500)
    c.record_request(-5, "500")
    c.record_request(0.1, 500.9)
    c.record_request(0.1, True)
    c.record_request("bad", 200)
    c.record_request(0.2, 200, is_probe="false")
    snap = c.collect_snapshot()
    assert all(math.isfinite(v) for v in snap.values())
    # Only the three real-int statuses (500, 200, 200) count; garbage
    # latencies never enter the window, so p99 is the one real sample.
    assert snap["error_rate_percent"] == pytest.approx(100.0 / 3)
    assert snap["latency_p99_ms"] == 200.0
    assert c.probe_stats() == {"requests": 0, "five_xx": 0}


def test_audit_health_garbage_never_crashes_or_fakes():
    c = m.MetricCollector()
    c._audit_write_health = lambda: {
        "oldest_inflight_age_seconds": "bad", "failing": "false"}
    snap = c.collect_snapshot()
    assert snap["audit_log_lag_seconds"] == 0.0
    assert snap["audit_write_failing"] == 0.0
    c._audit_write_health = lambda: ["x"]
    snap = c.collect_snapshot()
    assert snap["audit_log_lag_seconds"] == 0.0
    assert snap["audit_write_failing"] == 0.0
    c._audit_write_health = lambda: {
        "oldest_inflight_age_seconds": float("inf"), "failing": True}
    snap = c.collect_snapshot()
    assert math.isfinite(snap["audit_log_lag_seconds"])
    assert snap["audit_write_failing"] == 1.0


def test_reliability_registry_garbage_shapes():
    from src.reliability.metrics import (
        Counter, Histogram, MetricRegistry, collect_prometheus_text)

    reg = MetricRegistry()
    with pytest.raises(TypeError):
        reg.register(object())
    assert reg.get(["x"]) is None
    assert reg.get(None) is None
    with pytest.raises(TypeError):
        collect_prometheus_text(object())
    with pytest.raises(ValueError):
        Counter("mc_counter_total", "bad\ud800")
    with pytest.raises(ValueError):
        Histogram("mc_hist", "", buckets={1: 2, 2: 3})
    with pytest.raises(ValueError):
        Histogram("mc_hist2", "", buckets="abc")
