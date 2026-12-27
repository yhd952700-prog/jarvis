"""monitor-check 续批 b: health_check monitoring residual shapes."""
import math

from src.health.health_check import (
    AggregatedHealthResult,
    CheckType,
    FunctionHealthCheck,
    HealthCheck,
    HealthCheckHistoryEntry,
    HealthCheckRegistry,
    HealthCheckResult,
    HealthStatus,
)


def test_result_garbage_shapes_judged():
    r = HealthCheckResult(
        name={"token": "s"}, status="HEALTHY", message={"token": "s"},
        details={"token": "s", "ok": 1}, duration_seconds=float("nan"),
        timestamp="x", check_type="liveness")
    d = r.to_dict()
    assert d["name"] == "unknown"
    assert d["status"] == "HEALTHY"
    assert d["message"] == ""
    assert "s" not in d["details"].values()
    assert d["duration_seconds"] == 0.0
    assert d["timestamp"] == 0.0
    assert d["check_type"] == "liveness"
    # tampered after construction: to_dict re-judges, never crashes/rides
    r.status = {"token": "s"}
    r.details = {"token": "s"}
    r.duration_seconds = float("inf")
    d = r.to_dict()
    assert d["status"] == "UNKNOWN"
    assert "s" not in d["details"].values()
    assert d["duration_seconds"] == 0.0


def test_is_worse_than_garbage():
    assert HealthStatus.UNHEALTHY.is_worse_than(HealthStatus.HEALTHY) is True
    assert HealthStatus.HEALTHY.is_worse_than("DEGRADED") is False
    assert HealthStatus.HEALTHY.is_worse_than(None) is False
    assert HealthStatus.HEALTHY.is_worse_than({"x": 1}) is False


def test_aggregated_garbage_judged():
    good = HealthCheckResult(name="a", status=HealthStatus.HEALTHY)
    agg = AggregatedHealthResult(
        status="DEGRADED",
        checks={"a": good, "bad": {"x": 1}, 3: good},
        total_checks="3", healthy_count=-1, degraded_count=True,
        duration_seconds=float("inf"), timestamp=float("nan"))
    d = agg.to_dict()
    assert d["status"] == "DEGRADED"
    assert list(d["checks"]) == ["a"]
    assert d["total_checks"] == 1
    assert d["healthy_count"] == 1
    assert d["degraded_count"] == 0
    assert d["duration_seconds"] == 0.0
    assert d["timestamp"] == 0.0
    agg.checks = "garbage"
    assert agg.to_dict()["checks"] == {}


def test_check_ctor_garbage_judged():
    c = HealthCheck(name={"token": "s"}, check_type="startup",
                    timeout=float("nan"), critical="false")
    assert c.name == "unknown"
    assert c.check_type is CheckType.STARTUP
    assert c.timeout == 5.0
    assert c.critical is True  # garbage flag reads default, fail-closed
    c2 = HealthCheck(name="  db  ", check_type={"x": 1}, timeout=-1,
                     critical=False)
    assert c2.name == "db"
    assert c2.check_type is CheckType.READINESS
    assert c2.timeout == 5.0
    assert c2.critical is False
    assert HealthCheck(name="a", timeout=10 ** 9).timeout <= 3600


def test_function_check_garbage_returns():
    hc = FunctionHealthCheck(
        "a", lambda: (HealthStatus.HEALTHY, {"token": "s"},
                      {"token": "s", "ok": 2}))
    d = hc.check().to_dict()
    assert d["message"] == ""
    assert "s" not in d["details"].values()
    # exact status value text is a real status, not UNKNOWN
    hc = FunctionHealthCheck("a", lambda: ("HEALTHY", "ok"))
    assert hc.check().status is HealthStatus.HEALTHY
    # bare string return is not proof of health
    hc = FunctionHealthCheck("a", lambda: "all good")
    assert hc.check().status is HealthStatus.UNKNOWN
    # non-callable is a wiring error at construction, not fake unhealthy
    try:
        FunctionHealthCheck("a", "nope")
        raise AssertionError("non-callable accepted")
    except TypeError:
        pass


def test_execute_tampered_result_never_crashes():
    class DictResult(HealthCheck):
        def check(self):
            return {"status": "HEALTHY"}

    r = DictResult("a").execute()
    assert r.status is HealthStatus.UNKNOWN
    assert r.name == "a"

    class StrStatus(HealthCheck):
        def check(self):
            return HealthCheckResult(name="x", status="HEALTHY",
                                     timestamp="garbage")

    r = StrStatus("a").execute()
    assert r.status is HealthStatus.HEALTHY
    assert r.timestamp > 0
    # exception text with secrets never rides message/details
    def boom():
        raise RuntimeError("token=supersecretvalue")
    r = FunctionHealthCheck("a", boom).execute()
    assert r.status is HealthStatus.UNHEALTHY
    assert "supersecretvalue" not in r.message
    assert "supersecretvalue" not in str(r.details)


def test_registry_garbage_shapes():
    for size, expected in [("100", 100), (-1, 100), (True, 100),
                           (10 ** 9, 10000), (5, 5), (0, 0)]:
        assert HealthCheckRegistry(history_size=size)._history_size == expected
    reg = HealthCheckRegistry()
    reg.register(FunctionHealthCheck("a", lambda: True))
    reg.check_one("a")
    assert len(reg.get_history("a", limit=0)) == 0
    assert len(reg.get_history("a", limit=-1)) == 1  # garbage -> default
    assert len(reg.get_history("a", limit="1")) == 1
    assert reg.get_trend("a", window="5")["available"] is True
    assert reg.unregister({"x": 1}) is False
    assert reg.get_check(["a"]) is None
    assert reg.list_checks(check_type="readiness") == ["a"]
    assert reg.list_checks(check_type={"x": 1}) == ["a"]
    assert reg.check_all(check_type="readiness").total_checks == 1
    # registering garbage / container-name check never crashes registry
    try:
        reg.register({"name": "x"})
        raise AssertionError("garbage check registered")
    except TypeError:
        pass
    reg2 = HealthCheckRegistry()
    reg2.register(HealthCheck(name={"token": "s"}))
    assert reg2.list_checks() == ["unknown"]


def test_registry_tampered_history_trend():
    reg = HealthCheckRegistry()
    reg.register(FunctionHealthCheck("a", lambda: True))
    reg.check_one("a")
    reg._history["a"].append(HealthCheckHistoryEntry(
        result=HealthCheckResult(name="a", status="HEALTHY",
                                 duration_seconds="x"),
        timestamp="y"))
    reg._history["a"].append("garbage-row")
    trend = reg.get_trend("a")
    assert trend["available"] is True
    assert math.isfinite(trend["avg_duration_seconds"])
    assert trend["window_size"] == 2
