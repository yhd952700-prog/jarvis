"""decision-check 20261227: decision-twin adapter/verdict judged."""
import pytest

SECRET = "SECRETXYZ"


def _evil_dict():
    class E(dict):
        def get(self, *a, **k):
            raise RuntimeError(SECRET)
    return E()


def test_envelope_build_kind_fact_judged():
    from src.dual_engine import decision_twin as dtc

    assert dtc.envelope_space_id(None) == "global_legacy"
    assert dtc.envelope_space_id(" s1 ") == "s1"
    for bad in ({"api_key": SECRET}, ["x"], "x" * 100000,
                type("E", (str,), {
                    "strip": lambda s: (_ for _ in ()).throw(
                        RuntimeError(SECRET))})("s1")):
        with pytest.raises(dtc.DecisionTwinContractError) as e:
            dtc.envelope_space_id(bad)
        assert SECRET not in str(e.value)
    with pytest.raises(dtc.DecisionTwinContractError):
        dtc.build_request(["add"], "s1")
    with pytest.raises(dtc.DecisionTwinContractError) as e:
        dtc.build_request(SECRET, "s1")
    assert SECRET not in str(e.value)
    with pytest.raises(dtc.DecisionTwinContractError):
        dtc.build_request("add", "s1", "abc")
    with pytest.raises(dtc.DecisionTwinContractError):
        dtc.build_request("add", "s1", _evil_dict())
    req = dtc.build_request("add", "s1", {
        "api_key": SECRET, "consent_is_true": True,
        "kind": {"kind": "text", "text": "boundary"},
        "clean_length": 3})
    assert SECRET not in repr(req)
    assert req["params"]["clean_length"] == 3
    # kind fact: evil/huge text never crosses, true kind preserved
    assert dtc.kind_fact("boundary") == {
        "kind": "text", "text": "boundary"}
    assert dtc.kind_fact("x" * 100000)["kind"] == "other"
    evil = type("E", (str,), {})("boundary")
    assert dtc.kind_fact(evil)["kind"] == "other"
    assert dtc.kind_fact(["boundary"]) == {"kind": "unhashable"}


def test_unwrap_judged():
    from src.dual_engine import decision_twin as dtc

    with pytest.raises(dtc.DecisionTwinContractError):
        dtc.unwrap_response("nope")
    with pytest.raises(dtc.DecisionTwinContractError):
        dtc.unwrap_response(_evil_dict())
    with pytest.raises(dtc.DecisionTwinContractError) as e:
        dtc.unwrap_response({"ok": False, "error": {
            "name": {"k": SECRET}, "message": {"k": SECRET},
            "reason": {"k": SECRET}}})
    assert SECRET not in str(e.value)
    with pytest.raises(dtc.DecisionTwinContractError) as e:
        dtc.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET, "reason": SECRET}})
    assert SECRET not in str(e.value)
    # true TS refusal stays typed
    with pytest.raises(dtc.DecisionTwinRefusalError) as e:
        dtc.unwrap_response({"ok": False, "error": {
            "name": "DecisionTwinCoreError",
            "reason": "unhashable_kind",
            "message": "unhashable stored kind"}})
    assert e.value.reason == "unhashable_kind"


def test_transport_sidecar_no_echo_no_garbage_touch():
    from src.dual_engine import decision_twin as dtc
    from src.dual_engine.computer import SidecarUnavailableError

    def boom(req):
        raise RuntimeError(SECRET)
    with pytest.raises(SidecarUnavailableError) as e:
        dtc.DecisionTwinClient(boom).call("add", "s1", {})
    assert SECRET not in str(e.value)

    calls = []

    class Side:
        def call(self, *a, **k):
            calls.append((a, k))
            raise RuntimeError(SECRET)
    with pytest.raises(SidecarUnavailableError) as e:
        dtc.sidecar_transport(Side())(
            {"space_id": "s1", "method": "add", "params": {}})
    assert SECRET not in str(e.value)
    calls.clear()
    for req in ({"space_id": {"k": SECRET}, "method": "add",
                 "params": {}},
                {"space_id": "s1", "method": ["add"], "params": {}},
                {"space_id": "s1", "method": "add", "params": "abc"},
                "garbage"):
        with pytest.raises(SidecarUnavailableError):
            dtc.sidecar_transport(Side())(req)
    assert calls == []

    class Ok:
        def call(self, *a, **k):
            calls.append((a, k))
            return {"outcome": {"ok": True, "reason": None}}
    out = dtc.sidecar_transport(Ok())(
        {"space_id": "s1", "method": "add",
         "params": {"api_key": SECRET, "consent_is_true": True}})
    assert out["ok"] is True and SECRET not in repr(calls)

    class Garbage:
        def call(self, *a, **k):
            return "garbage"
    with pytest.raises(SidecarUnavailableError):
        dtc.sidecar_transport(Garbage())(
            {"space_id": "s1", "method": "add", "params": {}})


class _E:
    def __init__(self, v):
        self.value = v


class _K:
    def __init__(self, rows=None):
        self.rows = rows

    def recall(self, k, tier_filter=None, space_id=None):
        return _E(self.rows) if self.rows is not None else None

    def store(self, k, v, tier=None, tags=None, space_id=None):
        self.rows = v

    def delete_by_key(self, k, space_id=None):
        self.rows = None


def test_verdict_backfill_exact_shapes(monkeypatch):
    from src.ai import decision_twin as dt

    for verdict in (
            {"ok": False, "reason": {"api_key": SECRET}},
            {"ok": True, "reason": None, "api_key": SECRET},
            {"ok": "false", "reason": "consent_required"},
            {"ok": False, "reason": SECRET},
            _evil_dict()):
        k = _K()
        monkeypatch.setattr(dt, "_judge", lambda m, sp, p: verdict)
        with pytest.raises(dt.DecisionTwinError) as e:
            dt.add_entry("boundary", "hi", consent=True, kernel=k)
        assert SECRET not in str(e.value) and k.rows is None
    # true shapes preserved
    monkeypatch.setattr(dt, "_judge",
                        lambda m, sp, p: {"ok": True, "reason": None})
    k = _K()
    assert dt.add_entry("boundary", "hi", consent=True,
                        kernel=k)["kind"] == "boundary"
    for verdict in (
            {"total": 0, "consent_required": True, "counts": {
                "decision_style": 0, "relationship": 0,
                "boundary": 0, "api_key": SECRET}},
            {"total": 0, "consent_required": "false", "counts": {
                "decision_style": 0, "relationship": 0,
                "boundary": 0}},
            _evil_dict()):
        monkeypatch.setattr(dt, "_judge", lambda m, sp, p: verdict)
        with pytest.raises(dt.DecisionTwinError) as e:
            dt.summary(kernel=_K())
        assert SECRET not in str(e.value)
    rows = [{"id": "a1", "kind": "boundary", "text": "x"}]
    for verdict in (
            {"deleted": True, "kept_indices": [],
             "clear_key": True, "api_key": SECRET},
            {"deleted": "false", "kept_indices": [0],
             "clear_key": False}):
        k = _K([dict(r) for r in rows])
        monkeypatch.setattr(dt, "_judge", lambda m, sp, p: verdict)
        with pytest.raises(dt.DecisionTwinError):
            dt.delete_entry("a1", kernel=k)
        assert k.rows == rows
    for verdict in ({"count": 1, "clear_key": True,
                     "api_key": SECRET},
                    {"count": "1", "clear_key": True}):
        k = _K([dict(r) for r in rows])
        monkeypatch.setattr(dt, "_judge", lambda m, sp, p: verdict)
        with pytest.raises(dt.DecisionTwinError):
            dt.clear_entries(kernel=k)
        assert k.rows == rows
