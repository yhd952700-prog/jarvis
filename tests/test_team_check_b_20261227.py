"""team-check-b guards: team summary contract fail-closed."""
from __future__ import annotations

import pytest

from src.dual_engine import team_summary as ts

SECRET = {"api_key": "SECRET123"}


def test_envelope_and_build_judged():
    assert ts.envelope_space_id(SECRET) == "global_legacy"
    assert ts.envelope_space_id("x" * 100000) == "global_legacy"
    assert ts.envelope_space_id(" sp ") == "sp"
    with pytest.raises(ts.TeamSummaryContractError) as e:
        ts.build_request(["summarize"], "global_legacy", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(ts.TeamSummaryContractError) as e:
        ts.build_request("evil" + str(SECRET), "global_legacy", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(ts.TeamSummaryContractError):
        ts.build_request("summarize", "global_legacy", "abc")
    req = ts.build_request("summarize", "global_legacy", dict(SECRET))
    assert "api_key" not in req["params"]
    with pytest.raises(Exception) as e:
        ts.build_request("summarize", SECRET, {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(Exception):
        ts.build_request("summarize", "x" * 100000, {})


def test_unwrap_judged():
    with pytest.raises(ts.TeamSummaryContractError):
        ts.unwrap_response("garbage")
    with pytest.raises(ts.TeamSummaryContractError) as e:
        ts.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET,
            "reason": SECRET, "params": SECRET}})
    assert "SECRET" not in str(e.value)
    with pytest.raises(ts.TeamSummaryContractError):
        ts.unwrap_response({"ok": False, "error": "garbage"})
    with pytest.raises(ts.TeamSummaryRefusalError) as e:
        ts.unwrap_response({"ok": False, "error": {
            "name": "TeamSummaryCoreError", "message": "no",
            "reason": "bad_input", "params": dict(SECRET)}})
    assert e.value.reason == "bad_input"
    assert "api_key" not in e.value.params
    assert ts.unwrap_response({"ok": True, "result": 1}) == 1


def test_client_fail_closed():
    def boom(req):
        raise RuntimeError("down SECRET123")
    with pytest.raises(Exception) as e:
        ts.TeamSummaryClient(boom).call("summarize", "global_legacy", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(ts.TeamSummaryContractError):
        ts.TeamSummaryClient(lambda r: "garbage").call(
            "summarize", "global_legacy", {})


def test_sidecar_judged_zero_touch():
    calls = []

    class SC:
        def call(self, *a, **k):
            calls.append((a, k))
            return "garbage"
    transport = ts.sidecar_transport(SC())
    with pytest.raises(Exception) as e:
        transport({"space_id": SECRET, "method": ["x"], "params": "abc"})
    assert "SECRET" not in str(e.value)
    assert calls == []
    with pytest.raises(Exception):
        transport({"space_id": "global_legacy",
                   "method": "summarize", "params": {}})
    assert len(calls) == 1

    class SC2:
        def call(self, *a, **k):
            raise RuntimeError("down SECRET123")
    with pytest.raises(Exception) as e:
        ts.sidecar_transport(SC2())(
            {"space_id": "global_legacy", "method": "summarize",
             "params": {}})
    assert "SECRET" not in str(e.value)
