"""schedule-check-b: office/natural dual contracts + intel allow gate."""
import pytest

from src.dual_engine import natural_schedule as nat
from src.dual_engine import office_scheduling_judgement as off


def test_office_envelope_build_judged():
    assert off.envelope_space_id({"api_key": "SECRET"}) == "global_legacy"
    assert off.envelope_space_id("x" * 100000) == "global_legacy"
    assert off.envelope_space_id(" space1 ") == "space1"
    for bad in (["find_conflicts"], "evilSECRET"):
        with pytest.raises(off.OfficeSchedulingContractError) as e:
            off.build_request(bad, "space1", {})
        assert "SECRET" not in str(e.value)
    with pytest.raises(off.OfficeSchedulingContractError):
        off.build_request("find_conflicts", "space1", "abc")
    req = off.build_request("find_conflicts", "space1",
                            {"api_key": "SECRET", "phase": "space"})
    assert req["params"] == {"phase": "space"}
    with pytest.raises(Exception) as e:
        off.build_request("find_conflicts", {"api_key": "SECRET"}, {})
    assert "SECRET" not in str(e.value)


def test_office_unwrap_transport_sidecar_judged():
    for bad in (["x"], {"ok": False, "error": "SECRET"},
                {"ok": False, "error": {"name": {"api_key": "SECRET"},
                                         "message": ["SECRET"]}}):
        with pytest.raises(off.OfficeSchedulingContractError) as e:
            off.unwrap_response(bad)
        assert "SECRET" not in str(e.value)
    with pytest.raises(off.OfficeSchedulingRefusalError) as e:
        off.unwrap_response({"ok": False, "error": {
            "name": "OfficeSchedulingCoreError", "reason": "bad_window",
            "message": "no", "params": {"api_key": "SECRET"}}})
    assert e.value.params == {}
    client = off.OfficeSchedulingClient(
        lambda req: (_ for _ in ()).throw(RuntimeError("SECRET boom")))
    with pytest.raises(Exception) as e:
        client.call("find_conflicts", "space1", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(Exception):
        off.OfficeSchedulingClient("nope").call(
            "find_conflicts", "space1", {})

    class BadOutcome:
        def call(self, *a, **k):
            return ["notmap"]
    with pytest.raises(Exception) as e:
        off.sidecar_transport(BadOutcome())(
            {"space_id": "space1", "method": "find_conflicts",
             "params": {}})
    assert "malformed" in str(e.value)
    seen = {}

    class Capture:
        def call(self, *a, **k):
            seen.update(a=a, k=k)
            return {"outcome": {"action": "ok"}}
    with pytest.raises(Exception):
        off.sidecar_transport(Capture())(
            {"space_id": {"api_key": "SECRET"}, "method": ["x"],
             "params": "abc"})
    assert seen == {}  # garbage envelope never reaches sidecar


def test_natural_contract_judged():
    assert nat.envelope_space_id({"api_key": "SECRET"}) == "global_legacy"
    with pytest.raises(nat.NaturalScheduleContractError) as e:
        nat.build_request(["parse_natural_schedule"], "space1", {})
    assert "SECRET" not in str(e.value)
    req = nat.build_request("parse_natural_schedule", "space1",
                            {"api_key": "SECRET", "text": "daily 9am"})
    assert req["params"] == {"text": "daily 9am"}
    with pytest.raises(nat.NaturalScheduleContractError) as e:
        nat.unwrap_response("SECRET")
    assert "SECRET" not in str(e.value)
    client = nat.NaturalScheduleClient(
        lambda req: (_ for _ in ()).throw(RuntimeError("SECRET boom")))
    with pytest.raises(Exception) as e:
        client.call("parse_natural_schedule", "space1", {"text": "x"})
    assert "SECRET" not in str(e.value)


def test_natural_adapter_outcome_bounded():
    from src.tasks.natural_schedule import (
        NaturalScheduleUnavailable, parse_natural_schedule)

    class Fake:
        def call(self, *a, **k):
            return {"cron": "0 9 * * *", "description": "x" * 100000}
    with pytest.raises(NaturalScheduleUnavailable):
        parse_natural_schedule("daily", client=Fake())

    class Fake2:
        def call(self, *a, **k):
            return {"cron": "0 9 * * *", "description": "daily 9am"}
    assert parse_natural_schedule("daily", client=Fake2())["cron"] \
        == "0 9 * * *"


def test_intel_allow_network_only_true(monkeypatch):
    from src.intel import scheduling
    monkeypatch.setattr(scheduling, "_weekly_judge",
                        lambda *a, **k: {"action": "explicit"})
    assert scheduling._allow_network(True) is True
    assert scheduling._allow_network(False) is False
    assert scheduling._allow_network("false") is False
    assert scheduling._allow_network({"x": 1}) is False
    assert scheduling._allow_network(1) is False
