"""plugin-check-d guards: plugin list adapter + verdict fail closed."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.common.plugin_value import plugin_list_plan_or_none
from src.dual_engine import plugin_list as contract


def test_envelope_and_build_judged():
    assert contract.envelope_space_id({"api_key": "SECRET"}) == "global_legacy"
    assert contract.envelope_space_id("x" * 100000) == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"
    with pytest.raises(contract.PluginListContractError) as ei:
        contract.build_request(["resolve"], "global_legacy", {})
    assert "SECRET" not in str(ei.value)
    with pytest.raises(contract.PluginListContractError) as ei:
        contract.build_request("evilSECRET", "global_legacy", {})
    assert "SECRET" not in str(ei.value)
    with pytest.raises(contract.PluginListContractError):
        contract.build_request("resolve", "global_legacy", "abc")
    req = contract.build_request(
        "resolve", "global_legacy",
        {"api_key": "SECRET", "plugin_facts": [{"active": True}]})
    assert req["params"] == {"plugin_facts": [{"active": True}]}


def test_unwrap_no_echo():
    for resp in ["junk", {"ok": False, "error": "junk"},
                 {"ok": False, "error": {"name": {"x": "SECRET"},
                                         "message": ["SECRET"]}}]:
        with pytest.raises(contract.PluginListContractError) as ei:
            contract.unwrap_response(resp)
        assert "SECRET" not in str(ei.value)
    with pytest.raises(contract.PluginListRefusalError) as ei:
        contract.unwrap_response({"ok": False, "error": {
            "name": "PluginListCoreError", "reason": "bad_facts",
            "message": "refused", "params": {"api_key": "SECRET"}}})
    assert ei.value.reason == "bad_facts"
    assert ei.value.params == {}
    assert contract.unwrap_response(
        {"ok": True, "result": {"total": 0}}) == {"total": 0}


def test_client_and_sidecar_no_echo_zero_reach():
    def bad_transport(req):
        raise RuntimeError("SECRET client")

    with pytest.raises(contract.SidecarUnavailableError) as ei:
        contract.PluginListClient(bad_transport).call(
            "resolve", "global_legacy", {})
    assert "SECRET" not in str(ei.value)

    calls = []

    class Boom:
        def call(self, *a, **k):
            calls.append((a, k))
            raise RuntimeError("SECRET sidecar")

    transport = contract.sidecar_transport(Boom())
    with pytest.raises(contract.SidecarUnavailableError) as ei:
        transport({"space_id": {"api_key": "SECRET"},
                   "method": "resolve", "params": {}})
    assert calls == []
    with pytest.raises(contract.SidecarUnavailableError) as ei:
        transport({"space_id": "global_legacy",
                   "method": "resolve", "params": {}})
    assert "SECRET" not in str(ei.value)

    class NonMap:
        def call(self, *a, **k):
            return "junk"

    with pytest.raises(contract.SidecarUnavailableError):
        contract.sidecar_transport(NonMap())(
            {"space_id": "global_legacy", "method": "resolve",
             "params": {}})

    class Refusing:
        def call(self, *a, **k):
            raise RuntimeError("PluginListCoreError[bad_facts]: refused")

    out = contract.sidecar_transport(Refusing())(
        {"space_id": "global_legacy", "method": "resolve", "params": {}})
    assert out["ok"] is False
    assert out["error"]["reason"] == "bad_facts"


def test_judge_params_judged():
    with pytest.raises(contract.PluginListContractError):
        contract.judge("resolve", "global_legacy", "abc")


def test_plan_verdict_judged():
    good = {"visible_indices": [0, 2], "total": 2, "active": 1,
            "hidden": 1}
    assert plugin_list_plan_or_none(good, 3) == good
    for bad in ["junk", None,
                {"visible_indices": [-1], "total": 1, "active": 0,
                 "hidden": 0},
                {"visible_indices": [99], "total": 1, "active": 0,
                 "hidden": 0},
                {"visible_indices": [True], "total": 1, "active": 0,
                 "hidden": 0},
                {"visible_indices": [0, 0], "total": 2, "active": 0,
                 "hidden": 1},
                {"visible_indices": [0], "total": 999, "active": -5,
                 "hidden": "false"},
                {"visible_indices": "0", "total": 1, "active": 0,
                 "hidden": 2},
                {"visible_indices": [0], "total": 1, "active": 2,
                 "hidden": 2}]:
        assert plugin_list_plan_or_none(bad, 3) is None


def test_gateway_verdict_refill_fail_closed(monkeypatch):
    from src.gateway import plugins as pm
    from src.kernels.plugin import PluginStatus

    info = SimpleNamespace(
        plugin_id="p1", name="p1", version="1", kernel_type="t",
        status=PluginStatus.ACTIVE, activatable=True, is_builtin=False,
        capabilities=[], scope="global", error=None)

    class Reg:
        def list_plugins(self):
            return [info]

    monkeypatch.setattr(pm, "get_plugin_registry", lambda: Reg())
    for plan in [{"visible_indices": [-1], "total": 1, "active": 1,
                  "hidden": 0},
                 {"visible_indices": [99], "total": 1, "active": 0,
                  "hidden": 0},
                 {"visible_indices": [0], "total": 999, "active": -5,
                  "hidden": "false"},
                 "junk"]:
        monkeypatch.setattr(contract, "judge", lambda *a, _p=plan, **k: _p)
        with pytest.raises(Exception) as ei:
            pm.list_plugins(space_id=None, principal="owner", context=None)
        assert not isinstance(ei.value, (IndexError, TypeError, KeyError))
    monkeypatch.setattr(
        contract, "judge",
        lambda *a, **k: {"visible_indices": [0], "total": 1,
                         "active": 1, "hidden": 0})
    result = pm.list_plugins(space_id=None, principal="owner", context=None)
    assert result["total"] == 1
    assert [p["plugin_id"] for p in result["plugins"]] == ["p1"]
