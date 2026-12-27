"""summary-check-c guards: connect/project/owner summary contracts.

Residual dual-engine summary adapters (connect-apps, project,
owner) judged fail-closed like daily/team/graph summary; health
and daily summary judged surfaces are not redone. Probes were
temp-dir only with fake secret shapes.
"""
import pytest

import src.dual_engine.connect_apps_summary as ca
import src.dual_engine.owner_summary_judgement as ow
import src.dual_engine.project_summary as pj

SECRET = {"api_key": "SECRET123"}
ADAPTERS = [
    (ca, "summary", "ConnectAppsSummaryCoreError",
     ca.ConnectAppsSummaryContractError,
     ca.ConnectAppsSummaryRefusalError, ca.ConnectAppsSummaryClient),
    (pj, "summarize", "ProjectSummaryCoreError",
     pj.ProjectSummaryContractError,
     pj.ProjectSummaryRefusalError, pj.ProjectSummaryClient),
    (ow, "summary", "OwnerSummaryCoreError",
     ow.OwnerSummaryContractError,
     ow.OwnerSummaryRefusalError, ow.OwnerSummaryClient),
]


class EvilDict(dict):
    def items(self):
        raise RuntimeError("SECRET123")


class EvilList(list):
    def __iter__(self):
        raise RuntimeError("SECRET123")


class EvilStr(str):
    def __getitem__(self, key):
        raise RuntimeError("SECRET123")

    def strip(self, *args):
        raise RuntimeError("SECRET123")


def test_envelope_space_judged():
    for mod, *_ in ADAPTERS:
        assert mod.envelope_space_id(SECRET) == "global_legacy"
        assert mod.envelope_space_id("x" * 100000) == "global_legacy"
        assert mod.envelope_space_id(EvilStr("space-1")) == "global_legacy"
        assert mod.envelope_space_id(" space-1 ") == "space-1"
        assert mod.envelope_space_id(None) == "global_legacy"


def test_build_request_judged():
    for mod, method, _core, contract, _refusal, _client in ADAPTERS:
        with pytest.raises(contract) as exc:
            mod.build_request(["x"], "global_legacy")
        assert "SECRET123" not in str(exc.value)
        with pytest.raises(contract) as exc:
            mod.build_request("evil" + str(SECRET), "global_legacy")
        assert "SECRET123" not in str(exc.value)
        with pytest.raises(contract):
            mod.build_request(method, "global_legacy", "abc")
        req = mod.build_request(
            method, "global_legacy", dict(SECRET, phase="window"))
        assert "api_key" not in req["params"]
        assert req["params"]["phase"] == "window"
        with pytest.raises(Exception):
            mod.build_request(method, SECRET)
        with pytest.raises(Exception):
            mod.build_request(method, "x" * 100000)
        # Evil nested params never crash or echo.
        req = mod.build_request(method, "global_legacy", {
            "a": EvilDict(x=1), "b": EvilList([1]),
            "c": EvilStr("ok")})
        assert req["params"] == {"a": {"x": 1}, "b": [1], "c": "ok"}


def test_project_facts_depth_preserved():
    # Real project facts nest deeper than the generic log cleaner:
    # entries dicts must survive, never truncate to None.
    params = {"sort": False, "projects": [{
        "preview": False, "goals": [{
            "tasks": {"entries": [{"is_dict": True, "status": "done"}]},
            "artifacts": {"entries": [{"is_str": True}]}}]}]}
    req = pj.build_request("summarize", "global_legacy", params)
    goal = req["params"]["projects"][0]["goals"][0]
    assert goal["tasks"]["entries"] == [
        {"is_dict": True, "status": "done"}]
    assert goal["artifacts"]["entries"] == [{"is_str": True}]


def test_unwrap_judged():
    for mod, _m, core, contract, refusal, _client in ADAPTERS:
        with pytest.raises(contract):
            mod.unwrap_response(["x"])
        with pytest.raises(contract) as exc:
            mod.unwrap_response({"ok": False, "error": {
                "name": SECRET, "message": SECRET}})
        assert "SECRET123" not in str(exc.value)
        with pytest.raises(refusal) as exc:
            mod.unwrap_response({"ok": False, "error": {
                "name": core, "reason": "python_error:KeyError",
                "message": "no", "params": dict(SECRET, error_type="KeyError")}})
        assert exc.value.reason == "python_error:KeyError"
        assert "api_key" not in exc.value.params
        assert exc.value.params["error_type"] == "KeyError"
        assert mod.unwrap_response(
            {"ok": True, "result": {"a": 1}}) == {"a": 1}


def test_client_transport_neutral():
    for _mod, method, _core, _contract, _refusal, client in ADAPTERS:
        def boom(_request):
            raise RuntimeError("boom SECRET123")
        with pytest.raises(Exception) as exc:
            client(boom).call(method, "global_legacy")
        assert "SECRET123" not in str(exc.value)


def test_sidecar_judged():
    for mod, method, _core, _contract, _refusal, _client in ADAPTERS:
        class NonMap:
            def call(self, *args, **kwargs):
                return ["notmap"]
        with pytest.raises(Exception):
            mod.sidecar_transport(NonMap())(
                {"method": method, "space_id": "global_legacy",
                 "params": {}})

        class Boom:
            def call(self, *args, **kwargs):
                raise RuntimeError("down SECRET123")
        with pytest.raises(Exception) as exc:
            mod.sidecar_transport(Boom())(
                {"method": method, "space_id": "global_legacy",
                 "params": {}})
        assert "SECRET123" not in str(exc.value)

        seen = []

        class Spy:
            def call(self, *args, **kwargs):
                seen.append((args, kwargs))
                return {"outcome": {"ok": 1}}
        with pytest.raises(Exception):
            mod.sidecar_transport(Spy())(
                {"method": method, "space_id": SECRET, "params": "abc"})
        assert seen == []
        out = mod.sidecar_transport(Spy())(
            {"method": method, "space_id": "global_legacy",
             "params": dict(SECRET)})
        assert out == {"ok": True, "result": {"ok": 1}}
        assert "api_key" not in str(seen)


def test_connect_helpers_judged():
    assert ca.status_fact("connected") == {
        "kind": "str", "value": "connected"}
    assert ca.status_fact("x" * 100000)["kind"] == "other"
    assert ca.status_fact(EvilStr("connected"))["kind"] == "other"
    assert ca.stamp_fact(10 ** 400)["value"] == "Infinity"
    assert ca.stamp_fact(-(10 ** 400))["value"] == "-Infinity"
    assert ca.stamp_fact("2026-12-27")["kind"] == "str"
    assert ca.stamp_fact("x" * 100000)["kind"] == "other"
    assert ca.counts_from_entries([
        {"kind": "str", "value": "connected", "count": 2},
        {"kind": "other", "value": None, "count": 1},
    ]) == {"connected": 2, None: 1}
    for garbage in (
            "abc", ["x"], [{"kind": "str", "value": "a",
                            "count": "false"}],
            [{"kind": "str", "value": SECRET, "count": 1}],
            [{"kind": "str", "value": "a", "count": -5}],
            [{"kind": "str", "value": "a", "count": 1},
             {"kind": "str", "value": "a", "count": 2}]):
        with pytest.raises(ca.ConnectAppsSummaryContractError):
            ca.counts_from_entries(garbage)
