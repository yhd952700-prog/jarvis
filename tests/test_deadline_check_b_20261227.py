"""deadline-check-b guards: residual deadline verdict/contract shapes."""
import math
from datetime import datetime, timezone
from types import SimpleNamespace as NS

import pytest

SECRET = {"api_key": "SECRET123"}


def test_breach_window_contract_shapes():
    from src.dual_engine import breach_window as bw

    assert bw.envelope_space_id("global_legacy") == "global_legacy"
    assert bw.envelope_space_id(SECRET) == "global_legacy"
    assert bw.envelope_space_id("x" * 100000) == "global_legacy"
    assert bw.envelope_space_id(None) == "global_legacy"
    req = bw.build_request("deadline", "global_legacy",
                           {"api_key": "SECRET123",
                            "detected_at": {"value": 1}})
    assert "SECRET123" not in repr(req)
    assert req["params"]["detected_at"] == {"value": 1}
    for method, space, params in (
            (["deadline"], "global_legacy", {}),
            ("deadline", SECRET, {}),
            ("deadline", "global_legacy", "abc"),
            ("nope", "global_legacy", {})):
        with pytest.raises(bw.BreachWindowContractError) as caught:
            bw.build_request(method, space, params)
        assert "SECRET123" not in str(caught.value)
    with pytest.raises(bw.BreachWindowContractError) as caught:
        bw.unwrap_response("x")
    assert "SECRET123" not in str(caught.value)
    with pytest.raises(bw.BreachWindowContractError) as caught:
        bw.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET, "reason": SECRET}})
    assert "SECRET123" not in str(caught.value)
    # numeric fact: astronomical int is other, never OverflowError
    assert bw.numeric_fact(10 ** 400) == {"other": True}
    assert bw.numeric_fact(True) == {"bool": True}
    assert bw.numeric_fact(5) == {"value": 5.0}
    assert bw.numeric_fact(float("inf")) == {"special": "inf"}


def test_breach_window_transport_sidecar_shapes():
    from src.dual_engine import breach_window as bw
    from src.dual_engine.computer import SidecarUnavailableError

    def boom(request):
        raise RuntimeError("SECRET123")

    for transport in (boom, None):
        with pytest.raises(SidecarUnavailableError) as caught:
            bw.BreachWindowClient(transport).call(
                "deadline", "global_legacy", {})
        assert "SECRET123" not in str(caught.value)

    class Sidecar:
        def __init__(self, outcome=None, exc=None):
            self.outcome, self.exc, self.calls = outcome, exc, []

        def call(self, *args, **kwargs):
            self.calls.append((args, kwargs))
            if self.exc:
                raise self.exc
            return self.outcome

    # garbage envelope never reaches sidecar
    sidecar = Sidecar({"outcome": {}})
    with pytest.raises(SidecarUnavailableError):
        bw.sidecar_transport(sidecar)(
            {"space_id": SECRET, "method": ["x"], "params": "abc"})
    assert sidecar.calls == []
    # non-mapping outcome fail-closed, no crash
    with pytest.raises(SidecarUnavailableError):
        bw.sidecar_transport(Sidecar("x"))(
            {"space_id": "global_legacy", "method": "deadline",
             "params": {}})
    # sidecar exception text never echoes
    with pytest.raises(SidecarUnavailableError) as caught:
        bw.sidecar_transport(Sidecar(exc=RuntimeError("SECRET123")))(
            {"space_id": "global_legacy", "method": "deadline",
             "params": {}})
    assert "SECRET123" not in str(caught.value)
    # legit outcome passes
    out = bw.sidecar_transport(Sidecar({"outcome": {"within": True}}))(
        {"space_id": "global_legacy", "method": "window", "params": {}})
    assert out == {"ok": True, "result": {"within": True}}


def test_breach_adapter_verdict_shapes(monkeypatch):
    from src.compliance import breach as br

    class Record(br.BreachDeadlineMixin):
        _notification_window_seconds = 3600

        def __init__(self):
            self.detected_at = 1000.0
            self.notification_deadline = 0.0
            self.__post_init__()

    # tampered verdicts fail closed, never fake/computed garbage
    for verdict in ("x", {}, {"use_computed": "false",
                              "notification_deadline": 123},
                    {"use_computed": True, "notification_deadline": SECRET},
                    {"use_computed": True, "notification_deadline": "inf"},
                    {"use_computed": True, "notification_deadline": "nan"},
                    {"use_computed": True,
                     "notification_deadline": float("inf")}):
        monkeypatch.setattr(br, "_judge", lambda m, p, v=verdict: v)
        with pytest.raises(Exception) as caught:
            Record()
        assert "SECRET123" not in str(caught.value)
    monkeypatch.setattr(
        br, "_judge",
        lambda m, p: {"use_computed": True, "notification_deadline": 4600})
    assert Record().notification_deadline == 4600.0
    monkeypatch.setattr(
        br, "_judge", lambda m, p: {"use_computed": False})
    assert Record().notification_deadline == 0.0

    class Manager(br.BreachWindowMixin):
        _breaches = {"b": NS(notification_deadline=9999999999.0)}

    monkeypatch.setattr(br, "_judge", lambda m, p: {"within": "false"})
    assert Manager().is_within_notification_window("b") is False
    assert Manager().is_within_notification_window(["b"]) is False
    monkeypatch.setattr(br, "_judge", lambda m, p: {"within": True})
    assert Manager().is_within_notification_window("b") is True
    monkeypatch.setattr(br, "_judge", lambda m, p: "x")
    assert Manager().is_within_notification_window("b") is False


def test_global_legacy_deadline_verdict_shapes(monkeypatch):
    from src.common import global_legacy as gl

    monkeypatch.setattr(
        gl, "parse_iso",
        lambda v: datetime(2026, 1, 1, tzinfo=timezone.utc) if v else None)
    for verdict in ({"deadline_us": SECRET}, {"deadline_us": 10 ** 30},
                    {"deadline_us": "123"}, {"deadline_us": True},
                    {"deadline_us": 1.5}, "x", {}):
        monkeypatch.setattr(gl, "_judge", lambda m, p, v=verdict: v)
        with pytest.raises(Exception) as caught:
            gl.legacy_deadline("2026-01-01")
        assert "SECRET123" not in str(caught.value)
    monkeypatch.setattr(gl, "_judge", lambda m, p: {"deadline_us": None})
    assert gl.legacy_deadline("2026-01-01") is None
    base_us = int(datetime(2026, 1, 31, tzinfo=timezone.utc).timestamp()
                  * 1_000_000)
    monkeypatch.setattr(
        gl, "_judge", lambda m, p: {"deadline_us": base_us})
    assert gl.legacy_deadline("2026-01-01") == datetime(
        2026, 1, 31, tzinfo=timezone.utc)

    seen = {}
    monkeypatch.setattr(
        gl, "_judge",
        lambda m, p: seen.update(p) or {"visible": "false"})
    assert gl.legacy_visible(SECRET, "2026-01-01") is False
    assert seen["claimed"] is False  # container space never claims
    assert gl.legacy_visible("space-x", "2026-01-01") is False
    assert seen["claimed"] is True
    # garbage now reads current time, never crashes
    monkeypatch.setattr(gl, "_judge", lambda m, p: {"visible": True})
    assert gl.legacy_visible("", "2026-01-01", now="x") is True

    for verdict in ({"cutoff_us": SECRET}, {"cutoff_us": 10 ** 30}, "x"):
        monkeypatch.setattr(gl, "_judge", lambda m, p, v=verdict: v)
        with pytest.raises(Exception) as caught:
            gl.legacy_sql_visible_clause("s", "r")
        assert "SECRET123" not in str(caught.value)
    monkeypatch.setattr(
        gl, "_judge", lambda m, p: {"cutoff_us": base_us})
    clause, params = gl.legacy_sql_visible_clause("s", "r", now="x")
    assert "?" in clause and params[0].startswith("2026-01-31")


def test_registry_upcoming_deadlines_shapes():
    from src.compliance.registry import ComplianceRegistry

    registry = ComplianceRegistry()
    registry._gaps = {
        "a": NS(status="open", target_date=math.inf, gap_id="a",
                description=SECRET, severity=SECRET),
        "b": NS(status="open", target_date=math.nan, gap_id=SECRET,
                description="x" * 10000, severity="high"),
        "c": NS(status="open", target_date=10 ** 400, gap_id="c",
                description="ok", severity="low"),
        "d": "badrow",
        "e": NS(status="open", target_date=123.0, gap_id="e",
                description="ok", severity="low"),
        "f": NS(status="open", target_date=99.0, gap_id="f",
                description="first", severity="high"),
    }
    deadlines = registry.get_dashboard_data().upcoming_deadlines
    assert [d["gap_id"] for d in deadlines] == ["f", "e"]
    assert "SECRET123" not in repr(deadlines)
