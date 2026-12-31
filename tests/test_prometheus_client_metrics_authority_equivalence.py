"""prometheus-client 指标唯一权威等价/负测（全球扩展第十八批分片 A）。

旧面：src/reliability/metrics.py 手写第二套 Prometheus exposition，与
src/observability/metrics.py 的 prometheus_client 双权威。探针实测旧缺陷：
HELP 换行注入伪造指标行、9abc/中文非法名照收、Counter inc(NaN) 永久
污染且暴露 nan、Counter.set 可减小违单调、Gauge inf/nan 暴露非法格式、
Histogram 乱序/NaN 桶照收、空桶静默回落默认。

新契约：存储/累计/暴露格式全委托 prometheus_client（已直接声明
>=0.19、锁 0.26.0、Apache-2.0），本模块只保留既有 API 外壳
（Counter/Gauge/Histogram/MetricRegistry/counter/gauge/histogram/
collect_prometheus_text/sample/set/inc/dec/observe）与 fail-closed 门
（非法名、非有限/负增量、乱序桶一律 ValueError，绝不静默改名/污染）。
真实指标名（*_total counter、gauge、histogram）样本名不变；counter
另有标准 *_created 样本。Counter.set 只许单调推进（绝对值同步），
减小 fail-closed；audit refresh 改增量推进不误报 evidence missing。
"""
from __future__ import annotations

import math

import pytest

from src.reliability import metrics
from src.reliability.metrics import Counter, Gauge, Histogram, MetricRegistry


# ---------------------------------------------------------------- 等价面
def test_counter_total_name_and_value_preserved():
    c = Counter("audit_failure_total", "failed writes")
    c.inc(4)
    c.inc(2.5)
    assert c.sample() == 6.5
    text = "\n".join(c._prom_lines())
    assert "# TYPE audit_failure_total counter" in text
    assert "audit_failure_total 6.5" in text
    assert "audit_failure_created" in text  # 标准 created 样本


def test_counter_without_total_suffix_gets_library_sample_name():
    c = Counter("plain_counter", "demo")
    c.inc(4)
    text = "\n".join(c._prom_lines())
    assert "plain_counter_total 4.0" in text


def test_gauge_set_inc_dec_and_sample():
    g = Gauge("audit_evidence_status", "reachable")
    g.set(1)
    g.inc(0.5)
    g.dec(0.5)
    assert g.sample() == 1.0
    assert g._value == 1.0
    text = "\n".join(g._prom_lines())
    assert "# TYPE audit_evidence_status gauge" in text
    assert "audit_evidence_status 1.0" in text


def test_histogram_buckets_cumulative_sum_count():
    h = Histogram("jarvis_span_duration_seconds", "span", buckets=(0.1, 0.5, 1.0))
    for v in (0.05, 0.2, 0.2, 2.0):
        h.observe(v)
    assert h.sample() == pytest.approx(2.45)
    text = "\n".join(h._prom_lines())
    assert "# TYPE jarvis_span_duration_seconds histogram" in text
    assert 'jarvis_span_duration_seconds_bucket{le="0.1"} 1.0' in text
    assert 'jarvis_span_duration_seconds_bucket{le="0.5"} 3.0' in text
    assert 'jarvis_span_duration_seconds_bucket{le="+Inf"} 4.0' in text
    assert "jarvis_span_duration_seconds_count 4.0" in text
    assert "jarvis_span_duration_seconds_sum 2.45" in text


def test_registry_dedup_conflict_sorted_collect():
    reg = MetricRegistry()
    g1 = reg.register(Gauge("z_last"))
    assert reg.register(Gauge("z_last")) is g1
    reg.register(Counter("a_first_total"))
    with pytest.raises(TypeError):
        reg.register(Gauge("a_first_total"))
    text = reg.collect_text()
    assert text.index("# TYPE a_first_total") < text.index("# TYPE z_last")
    assert "\n\n" in text
    assert MetricRegistry().collect_text() == ""


def test_global_get_or_create_dedup_and_conflict():
    a = metrics.counter("global18_counter_total")
    assert metrics.counter("global18_counter_total") is a
    with pytest.raises(TypeError):
        metrics.gauge("global18_counter_total")
    text = metrics.collect_prometheus_text()
    assert "global18_counter_total" in text


def test_counter_set_absolute_sync_monotonic():
    c = Counter("sync_total")
    c.set(7)
    assert c.sample() == 7.0
    c.set(7)  # 同值同步幂等
    c.set(9)
    assert c.sample() == 9.0


# ---------------------------------------------------------------- 负测面
def test_help_newline_injection_escaped():
    c = Counter("inject_total", "desc\nfake_metric 999\n# TYPE fake counter")
    c.inc(1)
    lines = c._prom_lines()
    assert not any(line.startswith("fake_metric") for line in lines)
    assert not any(line == "# TYPE fake counter" for line in lines)
    assert "inject_total 1.0" in lines


@pytest.mark.parametrize("name", ["", "9abc", "has-dash", "指标", "a:b", "a b", None, 42])
def test_invalid_metric_name_fail_closed(name):
    with pytest.raises(ValueError):
        Gauge(name)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf"), -1, "1", None, True])
def test_counter_inc_rejects_nonfinite_negative_and_nonnumeric(bad):
    c = Counter("guard_total")
    c.inc(2)
    with pytest.raises(ValueError):
        c.inc(bad)
    assert c.sample() == 2.0  # 拒绝不污染


def test_counter_set_decrease_fail_closed():
    c = Counter("mono_total")
    c.set(10)
    with pytest.raises(ValueError):
        c.set(3)
    assert c.sample() == 10.0
    with pytest.raises(ValueError):
        c.set(float("nan"))


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "1", None, False])
def test_gauge_rejects_nonfinite_and_nonnumeric(bad):
    g = Gauge("guard_gauge")
    g.set(1)
    with pytest.raises(ValueError):
        g.set(bad)
    with pytest.raises(ValueError):
        g.inc(bad)
    with pytest.raises(ValueError):
        g.dec(bad)
    assert g.sample() == 1.0


@pytest.mark.parametrize(
    "buckets",
    [(1.0, 0.5), (0.5, 0.5), (float("nan"),), (float("inf"), 2.0), (), ("a", 1.0), (True, 2.0)],
)
def test_histogram_invalid_buckets_fail_closed(buckets):
    with pytest.raises(ValueError):
        Histogram("guard_hist", buckets=buckets)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "0.1", None, True])
def test_histogram_observe_rejects_nonfinite(bad):
    h = Histogram("guard_hist2", buckets=(0.1, 1.0))
    h.observe(0.05)
    with pytest.raises(ValueError):
        h.observe(bad)
    assert h.sample() == pytest.approx(0.05)


def test_description_must_be_str():
    with pytest.raises(ValueError):
        Gauge("desc_gauge", description=123)


def test_audit_refresh_counter_advances_by_delta_not_reset(monkeypatch):
    from src.reliability import audit_metrics

    base = audit_metrics.audit_failure_total.sample()
    monkeypatch.setattr(
        "src.kernels.audit.audit_failure_count", lambda: int(base) + 3
    )
    monkeypatch.setattr(
        "src.kernels.audit.audit_stats", lambda: {"total_events": 5}
    )
    status = audit_metrics.refresh_audit_metrics()
    assert status["store_reachable"] is True
    assert audit_metrics.audit_failure_total.sample() == base + 3
    # 再次 refresh 同值幂等；计数源回退（不应发生）也不减小、不误报
    monkeypatch.setattr("src.kernels.audit.audit_failure_count", lambda: 0)
    status = audit_metrics.refresh_audit_metrics()
    assert status["store_reachable"] is True
    assert audit_metrics.audit_failure_total.sample() == base + 3
    assert math.isfinite(audit_metrics.audit_failure_total.sample())
