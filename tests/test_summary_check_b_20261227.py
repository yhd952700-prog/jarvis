"""summary-check-b guards: daily-summary contract fail-closed."""
import pytest

import src.dual_engine.daily_summary as ds

SECRET = {"api_key": "SECRET123"}


def test_envelope_space_judged():
    assert ds.envelope_space_id(SECRET) == "global_legacy"
    assert ds.envelope_space_id("x" * 100000) == "global_legacy"
    assert ds.envelope_space_id(" space-1 ") == "space-1"
    assert ds.envelope_space_id(None) == "global_legacy"


def test_build_request_judged():
    with pytest.raises(ds.DailySummaryContractError) as e:
        ds.build_request(["build"], "global_legacy")
    assert "SECRET123" not in str(e.value)
    with pytest.raises(ds.DailySummaryContractError) as e:
        ds.build_request("evil" + str(SECRET), "global_legacy")
    assert "SECRET123" not in str(e.value)
    with pytest.raises(ds.DailySummaryContractError):
        ds.build_request("build", "global_legacy", "abc")
    req = ds.build_request("build", "global_legacy", dict(SECRET, day="2026-12-27"))
    assert "api_key" not in req["params"] and req["params"]["day"] == "2026-12-27"
    with pytest.raises(Exception):
        ds.build_request("build", SECRET)


def test_unwrap_judged():
    with pytest.raises(ds.DailySummaryContractError):
        ds.unwrap_response(["x"])
    with pytest.raises(ds.DailySummaryContractError) as e:
        ds.unwrap_response({"ok": False, "error": {"name": SECRET, "message": SECRET}})
    assert "SECRET123" not in str(e.value)
    with pytest.raises(ds.DailySummaryRefusalError) as e:
        ds.unwrap_response({"ok": False, "error": {
            "name": "DailySummaryCoreError", "reason": "bad_day", "message": "no"}})
    assert e.value.reason == "bad_day"
    assert ds.unwrap_response({"ok": True, "result": {"a": 1}}) == {"a": 1}


def test_client_transport_neutral():
    def boom(_):
        raise RuntimeError("boom SECRET123")
    with pytest.raises(ds.SidecarUnavailableError) as e:
        ds.DailySummaryClient(boom).call("build", "global_legacy")
    assert "SECRET123" not in str(e.value)


def test_sidecar_judged():
    class NonMap:
        def call(self, *a, **k):
            return ["notmap"]
    with pytest.raises(ds.SidecarUnavailableError):
        ds.sidecar_transport(NonMap())(
            {"method": "build", "space_id": "global_legacy", "params": {}})

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError("down SECRET123")
    with pytest.raises(ds.SidecarUnavailableError) as e:
        ds.sidecar_transport(Boom())(
            {"method": "build", "space_id": "global_legacy", "params": {}})
    assert "SECRET123" not in str(e.value)

    seen = []
    class Spy:
        def call(self, *a, **k):
            seen.append(a)
            return {"outcome": {"ok": 1}}
    with pytest.raises(ds.SidecarUnavailableError):
        ds.sidecar_transport(Spy())(
            {"method": "build", "space_id": SECRET, "params": "abc"})
    assert seen == []
    out = ds.sidecar_transport(Spy())(
        {"method": "build", "space_id": "global_legacy", "params": dict(SECRET)})
    assert out == {"ok": True, "result": {"ok": 1}}
    assert "api_key" not in str(seen)
