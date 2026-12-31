"""Skill record residual judgement guards (skill-check-c).

Probe-first (temp only, fake secret): the skill record dual
adapter (unlike binding/library, judged in skill-check-b)
stringified a container space into IPC, a huge/secret space
rode, unhashable method crashed, unknown method echoed, bare
params crashed, secret params rode, non-mapping response/
error crashed unwrap while container error reprs rode,
transport/sidecar exceptions echoed raw, a garbage envelope
touched the sidecar, a non-mapping outcome crashed, and
judge bare dict(params) crashed. Caller verdict backfill in
skill_store was unjudged: keep=[-1] wrapped to the last
capability, keep=[999] crashed, a garbage outcome read ok,
replay ref=999 crashed, a non-mapping verdict crashed.
Only exact TS shapes consistent with staged facts may pass;
garbage fails closed, nothing echoes.
"""
import json

import pytest

SECRET = "sk-" + "A" * 40


def test_envelope_shapes_judged():
    from src.dual_engine import skill_record as mod

    assert mod.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert mod.envelope_space_id("x" * 100000) == "global_legacy"
    assert mod.envelope_space_id(SECRET) == "global_legacy"
    assert mod.envelope_space_id(" team-1 ") == "team-1"
    for bad_method in (["name"], SECRET, None, 1):
        with pytest.raises(mod.SkillRecordContractError) as exc:
            mod.build_request(bad_method, "global_legacy", {})
        assert SECRET not in str(exc.value)
    with pytest.raises(Exception) as exc:
        mod.build_request("name", "x" * 100000, {})
    assert "xxx" not in str(exc.value)
    with pytest.raises(mod.SkillRecordContractError):
        mod.build_request("name", "global_legacy", "abc")
    req = mod.build_request(
        "name", "global_legacy",
        {"length": 3, "api_key": SECRET,
         "rows": [{"api_key": SECRET, "ok": True}]})
    assert SECRET not in json.dumps(req)
    assert req["params"]["rows"] == [{"ok": True}]
    with pytest.raises(mod.SkillRecordContractError):
        mod.judge("name", "global_legacy", "abc")


def test_unwrap_and_transport_judged():
    from src.dual_engine import skill_record as mod

    with pytest.raises(mod.SkillRecordContractError):
        mod.unwrap_response("nope")
    with pytest.raises(mod.SkillRecordContractError) as exc:
        mod.unwrap_response({"ok": False, "error": {
            "name": {"api_key": SECRET},
            "message": {"x": SECRET}, "reason": SECRET,
            "params": {"api_key": SECRET}}})
    assert SECRET not in str(exc.value)
    # Typed TS refusal stays typed, params cleaned.
    with pytest.raises(mod.SkillRecordRefusalError) as exc:
        mod.unwrap_response({"ok": False, "error": {
            "name": "SkillRecordCoreError",
            "message": "space mismatch", "reason": "space_mismatch",
            "params": {"api_key": SECRET, "ok": 1}}})
    assert exc.value.reason == "space_mismatch"
    assert SECRET not in json.dumps(exc.value.params)

    def boom(request):
        raise RuntimeError(SECRET)

    with pytest.raises(Exception) as exc:
        mod.SkillRecordClient(boom).call(
            "name", "global_legacy", {})
    assert SECRET not in str(exc.value)

    calls = []

    class Sidecar:
        def call(self, *args, **kwargs):
            calls.append((args, kwargs))
            return {"nope": 1}

    transport = mod.sidecar_transport(Sidecar())
    with pytest.raises(Exception):
        transport({"space_id": {"api_key": SECRET},
                   "method": SECRET,
                   "params": {"note": SECRET}})
    assert calls == []  # garbage never touches the sidecar
    with pytest.raises(Exception):
        transport({"space_id": "global_legacy",
                   "method": "name", "params": {}})

    class Boom:
        def call(self, *args, **kwargs):
            raise RuntimeError(SECRET)

    with pytest.raises(Exception) as exc:
        mod.sidecar_transport(Boom())(
            {"space_id": "global_legacy", "method": "name",
             "params": {}})
    assert SECRET not in str(exc.value)


def test_record_verdict_exact_shape():
    from src.common.skill_value import record_verdict_or_none

    caps = {"kind": "list", "iter_ref": None, "items": [
        {"conv_ref": None, "empty": False, "code": 0},
        {"conv_ref": None, "empty": False, "code": 1},
        {"conv_ref": None, "empty": False, "code": 0}]}
    assert record_verdict_or_none(
        "capabilities", {"outcome": "ok", "keep": [0, 1]}, caps)
    for bad in ({"outcome": "ok", "keep": [-1]},
                {"outcome": "ok", "keep": [999]},
                {"outcome": "ok", "keep": [0, 1, 2]},
                {"outcome": "garbage"},
                {"outcome": "ok", "keep": [0, 1], "extra": 1},
                "nope", None):
        assert record_verdict_or_none(
            "capabilities", bad, caps) is None
    name = {"conv_ref": None, "length": 3, "empty": False}
    assert record_verdict_or_none(
        "name", {"outcome": "ok"}, name)
    assert record_verdict_or_none(
        "name", {"outcome": "invalid", "code": "empty"},
        name) is None
    find = {"target_code": 1, "records": [
        {"conv_ref": None, "code": 0},
        {"conv_ref": None, "code": 1}]}
    assert record_verdict_or_none(
        "find", {"outcome": "ok", "index": 1}, find)
    assert record_verdict_or_none(
        "find", {"outcome": "ok", "index": -2}, find) is None
    # Garbage facts fail closed too.
    assert record_verdict_or_none(
        "name", {"outcome": "ok"},
        {"conv_ref": None, "length": "3", "empty": False}) is None
    assert record_verdict_or_none(
        "bogus", {"outcome": "ok"}, {}) is None


def test_store_backfill_judged(monkeypatch):
    from src.dual_engine import skill_record as contract
    from src.gateway import skill_store as ss

    monkeypatch.setattr(
        contract, "judge", lambda op, space, params: {
            "outcome": "ok", "keep": [-1]})
    with pytest.raises(Exception):
        ss.normalize_capabilities(["a", "b"])
    monkeypatch.setattr(
        contract, "judge", lambda op, space, params: {
            "outcome": "ok", "keep": [999]})
    with pytest.raises(Exception):
        ss.normalize_capabilities(["a"])
    monkeypatch.setattr(
        contract, "judge", lambda op, space, params: {"outcome": "garbage"})
    with pytest.raises(Exception):
        ss.normalize_name("Bob")
    monkeypatch.setattr(
        contract, "judge", lambda op, space, params: {
            "outcome": "replay", "ref": 999})
    with pytest.raises(Exception) as exc:
        ss.normalize_name("Bob")
    assert not isinstance(exc.value, IndexError)
    monkeypatch.setattr(contract, "judge", lambda op, space, params: "nope")
    with pytest.raises(Exception) as exc:
        ss.normalize_name("Bob")
    assert not isinstance(exc.value, AttributeError)
    # Legit verdict still passes.
    monkeypatch.setattr(
        contract, "judge", lambda op, space, params: {
            "outcome": "ok", "keep": [0]})
    assert ss.normalize_capabilities(["a", "a"]) == ["a"]
