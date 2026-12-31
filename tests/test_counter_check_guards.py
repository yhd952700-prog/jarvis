"""Counter-check guards (20261227): residual counter shapes fail-closed."""
import pytest

from src.ai.employee_store import EmployeeStore
from src.kernels import audit as audit_mod
from src.reliability.metrics import Counter, MetricRegistry


def test_counter_overflow_never_inf():
    c = Counter("guard_counter_overflow_total", "d")
    c.inc(1e308)
    with pytest.raises(ValueError):
        c.inc(1e308)
    assert c.sample() == 1e308
    assert "+Inf" not in "\n".join(c._prom_lines())
    c2 = Counter("guard_counter_set_total", "d")
    c2.set(1e308)
    with pytest.raises(ValueError):
        c2.inc(1e308)
    assert c2.sample() == 1e308


def test_counter_tampered_name_or_metric_neutral():
    c = Counter("guard_counter_tamper_total", "d")
    c.name = {"secret": "S3CR3T"}
    with pytest.raises(ValueError) as exc:
        c.sample()
    assert "S3CR3T" not in str(exc.value)
    c2 = Counter("guard_counter_tamper2_total", "d")
    c2._metric = None
    with pytest.raises(ValueError):
        c2.inc(1)


def test_registry_tampered_name_neutral():
    registry = MetricRegistry()
    metric = Counter("guard_counter_registry_total", "d")
    metric.name = ["S3CR3T"]
    with pytest.raises(TypeError) as exc:
        registry.register(metric)
    assert "S3CR3T" not in str(exc.value)


def test_employee_counter_delta_garbage():
    f = EmployeeStore._apply_counter_delta
    assert f(5, 3, 10) == 12
    assert f(5, 3, float("nan")) == 5
    assert f(5, 3, float("inf")) == 5
    assert f(float("nan"), 0, 10) == 10
    assert f(True, False, 10) == 10
    assert f(2, 10, 1) == 0
    assert f(5, 0, "10") == 5
    assert f("5", 0, 10) == 10
    assert f(5.5, 0.5, 10.0, as_float=True) == 15.0


def test_employee_counter_snapshot_container_id():
    snap = EmployeeStore._counter_snapshot(
        {"agents": [{"id": ["x"], "completed_tasks": 1},
                    {"id": {"secret": "S"}, "completed_tasks": 2},
                    {"id": "a1", "completed_tasks": "3"}],
         "total_tasks_submitted": float("nan")})
    assert list(snap["agents"]) == ["a1"]
    assert snap["agents"]["a1"]["completed_tasks"] == 0
    assert snap["totals"]["total_tasks_submitted"] == 0


def test_audit_failure_counter_garbage_never_raises():
    saved_total = audit_mod._audit_failure_total
    saved_ever = audit_mod._audit_failure_ever
    before = audit_mod.get_audit_failure_count()
    audit_mod.record_audit_failure(affected_writes="x")
    audit_mod.record_audit_failure(affected_writes={"secret": "S"})
    audit_mod.record_audit_failure(callers="ab")
    audit_mod.record_audit_failure(callers=[{"a": 1}, "x", 123])
    audit_mod.record_audit_failure(affected_writes=10 ** 9)
    after = audit_mod.get_audit_failure_count()
    audit_mod._audit_failure_total = saved_total
    audit_mod._audit_failure_ever = saved_ever
    # 1 + 1 + 1 + 1 valid descriptor + capped batch (<=10000)
    assert 5 <= after - before <= 10004


def test_audit_failure_count_tampered_reads_zero(monkeypatch):
    monkeypatch.setattr(audit_mod, "_audit_failure_total", {"secret": "S"})
    assert audit_mod.get_audit_failure_count() == 0
    monkeypatch.setattr(audit_mod, "_audit_failure_total", -5)
    assert audit_mod.get_audit_failure_count() == 0
