"""reminder-check-b: dual-engine reminder-time contract judged."""
import pytest

from src.dual_engine import reminder_time as r
from src.dual_engine.computer import MissingSpaceError, SidecarUnavailableError
from src.tasks.reminder_time import ReminderTimeUnavailable, parse_reminder

SECRET = {"api_key": "SECRET123"}


def test_envelope_and_build_judged():
    assert r.envelope_space_id(SECRET) == "global_legacy"
    assert r.envelope_space_id("x" * 100000) == "global_legacy"
    with pytest.raises(MissingSpaceError):
        r.build_request("parse_reminder", "x" * 100000, {})
    with pytest.raises(r.ReminderTimeContractError) as e:
        r.build_request(["x"], "s1", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(r.ReminderTimeContractError) as e:
        r.build_request("evilSECRET", "s1", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(r.ReminderTimeContractError):
        r.build_request("parse_reminder", "s1", "abc")
    req = r.build_request("parse_reminder", "s1", dict(SECRET, text="hi"))
    assert req["params"] == {"text": "hi"}


def test_unwrap_judged():
    with pytest.raises(r.ReminderTimeContractError):
        r.unwrap_response("x")
    with pytest.raises(r.ReminderTimeContractError) as e:
        r.unwrap_response({"ok": False, "error": SECRET})
    assert "SECRET123" not in str(e.value)
    with pytest.raises(r.ReminderTimeRefusalError) as e:
        r.unwrap_response({"ok": False, "error": {
            "name": "ReminderTimeError", "reason": "needs_clarification",
            "message": "几点?"}})
    assert e.value.reason == "needs_clarification"


def test_client_and_sidecar_judged():
    def boom(req):
        raise RuntimeError("SECRET123")
    with pytest.raises(SidecarUnavailableError) as e:
        r.ReminderTimeClient(boom).call("parse_reminder", "s1", {})
    assert "SECRET123" not in str(e.value)

    touched = []
    class Sidecar:
        def call(self, *a, **k):
            touched.append((a, k))
            return {"outcome": {"ok": 1}}
    t = r.sidecar_transport(Sidecar())
    with pytest.raises(SidecarUnavailableError):
        t({"space_id": SECRET, "method": "parse_reminder",
           "params": SECRET})
    assert touched == []
    assert t({"space_id": "s1", "method": "parse_reminder",
              "params": dict(SECRET, text="hi")}) == {
                  "ok": True, "result": {"ok": 1}}
    assert "SECRET123" not in repr(touched)

    class BadOutcome:
        def call(self, *a, **k):
            return "notmap"
    with pytest.raises(SidecarUnavailableError):
        r.sidecar_transport(BadOutcome())(
            {"space_id": "s1", "method": "parse_reminder", "params": {}})


def test_adapter_outcome_judged():
    class Client:
        def __init__(self, outcome):
            self.outcome = outcome
        def call(self, *a):
            return self.outcome
    base = {"run_at_epoch_us": 1767225600000000, "title": "开会",
            "repeat_kind": "once", "weekday": None, "hour": 9,
            "minute": 0, "time_text": "九点", "source_text": "九点开会",
            "lead_minutes": 0}
    assert parse_reminder("九点开会", client=Client(base)).title == "开会"
    for bad in (dict(base, title=SECRET), dict(base, run_at_epoch_us=True),
                dict(base, lead_minutes=10 ** 9),
                dict(base, repeat_kind="evil"), dict(base, hour=99)):
        with pytest.raises(ReminderTimeUnavailable):
            parse_reminder("x", client=Client(bad))
