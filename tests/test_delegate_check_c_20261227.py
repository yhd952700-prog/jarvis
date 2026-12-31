"""delegate-check-c guards: dual delegation adapter + verdict refill."""
import pytest

from src.dual_engine import delegation_registry as d
from src.ai import delegation_registry as r

S = {"api_key": "SECRET"}


def test_envelope_and_build_judged():
    assert d.envelope_space_id(S) == "global_legacy"
    assert d.envelope_space_id("x" * 100000) == "global_legacy"
    assert d.envelope_space_id("s1") == "s1"
    for bad in (["register"], "nope" + str(S), None):
        with pytest.raises(d.DelegationRegistryContractError) as e:
            d.build_request(bad, "global_legacy", {})
        assert "SECRET" not in str(e.value)
    with pytest.raises(d.DelegationRegistryContractError):
        d.build_request("register", "global_legacy", "abc")
    req = d.build_request("register", "global_legacy",
                          {"api_key": "SECRET", "spawn_paused": True})
    assert req["params"] == {"spawn_paused": True}
    with pytest.raises(Exception) as e:
        d.build_request("register", S, {})
    assert "SECRET" not in str(e.value)


def test_unwrap_judged():
    for bad in ("x", None, {"ok": False, "error": "boom SECRET"},
                {"ok": False, "error": {"name": S, "message": S,
                                         "reason": S}}):
        with pytest.raises(d.DelegationRegistryContractError) as e:
            d.unwrap_response(bad)
        assert "SECRET" not in str(e.value)
    with pytest.raises(d.DelegationRegistryRefusalError) as e:
        d.unwrap_response({"ok": False, "error": {
            "name": "DelegationRegistryCoreError",
            "reason": "space_mismatch", "message": "no"}})
    assert e.value.reason == "space_mismatch"
    assert d.unwrap_response({"ok": True, "result": {"a": 1}}) == {"a": 1}


def test_client_sidecar_judged():
    seen = []
    def boom(req):
        seen.append(req)
        raise RuntimeError("boom SECRET")
    c = d.DelegationRegistryClient(boom)
    with pytest.raises(Exception) as e:
        c.call("register", "global_legacy", S)
    assert "SECRET" not in str(e.value)
    assert seen[0]["params"] == {}
    with pytest.raises(Exception):
        d.DelegationRegistryClient(None).call(
            "register", "global_legacy", {})

    class SC:
        def call(self, *a, **k):
            return "garbage"
    with pytest.raises(Exception):
        d.sidecar_transport(SC())({"method": "register",
                                   "space_id": "global_legacy",
                                   "params": {}})
    class SC2:
        def call(self, *a, **k):
            raise RuntimeError("boom SECRET")
    with pytest.raises(Exception) as e:
        d.sidecar_transport(SC2())({"method": "register",
                                    "space_id": "global_legacy",
                                    "params": {}})
    assert "SECRET" not in str(e.value)
    called = []
    class SC3:
        def call(self, *a, **k):
            called.append(a)
            return {"outcome": {"decision": "accept"}}
    for bad in ("garbage", {"method": ["x"], "space_id": "global_legacy",
                            "params": {}},
                {"method": "register", "space_id": S, "params": {}},
                {"method": "register", "space_id": "global_legacy",
                 "params": "abc"}):
        with pytest.raises(Exception):
            d.sidecar_transport(SC3())(bad)
    assert called == []


def _with_verdict(monkeypatch, verdict):
    monkeypatch.setattr(r, "_register_verdict", lambda facts: verdict)


def test_verdict_refill_judged(monkeypatch):
    # Tampered accept must not bypass pause/cycle/mismatch facts.
    for verdict in (
        {"decision": "accept", "reason": None,
         "space_source": "declared", "depth": 1},
        {"decision": "accept", "reason": None,
         "space_source": "declared", "depth": 1, "api_key": "SECRET"},
        {"decision": "accept", "reason": None,
         "space_source": S, "depth": "x"},
        {"decision": "reject", "reason": S,
         "space_source": "none", "depth": 1},
        {"decision": "reject", "reason": "depth_exceeded",
         "space_source": "declared", "depth": 99},
        "garbage",
    ):
        _with_verdict(monkeypatch, verdict)
        reg = r.DelegationRegistry()
        reg.set_spawn_paused(True)
        with pytest.raises(r.DelegationRejected) as e:
            reg.register(parent_agent_id="p", child_agent_id="p",
                         space_id="s1")
        assert "SECRET" not in str(e.value)
        assert reg.list_active() == []


def test_verdict_legit_paths(monkeypatch):
    _with_verdict(monkeypatch, {"decision": "accept", "reason": None,
                                "space_source": "declared", "depth": 1})
    reg = r.DelegationRegistry()
    rec = reg.register(parent_agent_id="p", child_agent_id="c",
                       space_id="s1")
    assert rec.space_id == "s1" and len(reg.list_active()) == 1
    _with_verdict(monkeypatch, {"decision": "reject",
                                "reason": "spawn_paused",
                                "space_source": "declared", "depth": 1})
    reg2 = r.DelegationRegistry()
    reg2.set_spawn_paused(True)
    with pytest.raises(r.DelegationRejected):
        reg2.register(parent_agent_id="p", child_agent_id="c",
                      space_id="s1")
