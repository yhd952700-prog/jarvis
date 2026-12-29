"""parse-check 20261227 guards: llm-json adapter/verdict + strict object.

Probe-proved defects: container space repr (secret) into IPC,
unhashable/unknown method crash/echo, bare/secret params riding,
non-mapping response/error crash with container repr echo,
transport/sidecar exception raw echo, garbage sidecar outcome
accepted/missing outcome KeyError, caller verdict backfill
unjudged (garbage action fallthrough, raise source KeyError/secret,
container message repr, repair accept with no opener/scalar),
evil str subclass hooks throwing secret, and parse_json_object
duplicate keys last-wins / 1e999 inf / unbounded nodes.
"""
from __future__ import annotations

import sys
import types

import pytest

from src.common.validator_value import parse_json_object
from src.dual_engine import llm_json_judgement as contract

SECRET = "SECRETXYZ"


def test_envelope_build_unwrap_judged():
    assert contract.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert contract.envelope_space_id("x" * 100000) == "global_legacy"
    assert contract.envelope_space_id(" s1 ") == "s1"
    with pytest.raises(contract.LlmJsonContractError) as ei:
        contract.build_request(["x"], "global_legacy", {})  # type: ignore[arg-type]
    assert SECRET not in str(ei.value)
    with pytest.raises(contract.LlmJsonContractError) as ei:
        contract.build_request(SECRET, "global_legacy", {})
    assert SECRET not in str(ei.value)
    with pytest.raises(contract.LlmJsonContractError):
        contract.build_request("input_gate", {"api_key": SECRET}, {})  # type: ignore[arg-type]
    with pytest.raises(contract.LlmJsonContractError):
        contract.build_request("input_gate", "global_legacy", "abc")  # type: ignore[arg-type]
    facts = {"isinstance_error": False, "is_str": True,
             "strip_error": False, "strip_empty": False}
    req = contract.build_request(
        "input_gate", "global_legacy", facts)
    assert SECRET not in repr(req)
    # Extra secret-named key refuses, never silently drops
    # (parse-check-c exact staged facts).
    with pytest.raises(contract.LlmJsonContractError):
        contract.build_request(
            "input_gate", "global_legacy",
            {**facts, "api_key": SECRET})
    with pytest.raises(contract.LlmJsonContractError):
        contract.unwrap_response("x")  # type: ignore[arg-type]
    with pytest.raises(contract.LlmJsonContractError):
        contract.unwrap_response({"ok": "false", "result": {"action": "accept"}})
    with pytest.raises(contract.LlmJsonContractError) as ei:
        contract.unwrap_response({"ok": False, "error": {
            "name": {"api_key": SECRET}, "message": {"x": SECRET}}})
    assert SECRET not in str(ei.value)
    with pytest.raises(contract.LlmJsonRefusalError) as ei:
        contract.unwrap_response({"ok": False, "error": {
            "name": "LlmJsonCoreError", "reason": "bad_length",
            "message": SECRET, "params": {"api_key": SECRET}}})
    assert SECRET not in str(ei.value)
    assert SECRET not in repr(ei.value.params)


def test_client_sidecar_fail_closed_no_echo():
    seen = []

    def transport(req):
        seen.append(req)
        return {"ok": True, "result": {"action": "probe_length"}}

    client = contract.LlmJsonClient(transport)
    with pytest.raises(contract.LlmJsonContractError):
        client.call("input_gate", {"api_key": SECRET}, {})  # type: ignore[arg-type]
    assert seen == []

    def boom(req):
        raise RuntimeError(SECRET)

    with pytest.raises(contract.SidecarUnavailableError) as ei:
        contract.LlmJsonClient(boom).call(
            "input_gate", "global_legacy",
            {"isinstance_error": False, "is_str": True,
             "strip_error": False, "strip_empty": False})
    assert SECRET not in str(ei.value)

    class GarbageOutcome:
        def call(self, *a, **k):
            return {"outcome": "garbage"}

    with pytest.raises(contract.SidecarUnavailableError):
        contract.sidecar_transport(GarbageOutcome())(
            {"method": "input_gate", "space_id": "global_legacy",
             "params": {"isinstance_error": False, "is_str": True,
                        "strip_error": False,
                        "strip_empty": False}})

    class MissingOutcome:
        def call(self, *a, **k):
            return {}

    with pytest.raises(contract.SidecarUnavailableError):
        contract.sidecar_transport(MissingOutcome())(
            {"method": "input_gate", "space_id": "global_legacy",
             "params": {"isinstance_error": False, "is_str": True,
                        "strip_error": False,
                        "strip_empty": False}})

    class BoomSidecar:
        def call(self, *a, **k):
            raise RuntimeError(SECRET)

    with pytest.raises(contract.SidecarUnavailableError) as ei:
        contract.sidecar_transport(BoomSidecar())(
            {"method": "input_gate", "space_id": "global_legacy",
             "params": {"isinstance_error": False, "is_str": True,
                        "strip_error": False,
                        "strip_empty": False}})
    assert SECRET not in str(ei.value)


def _fake_judge(monkeypatch, seq):
    it = iter(seq)
    monkeypatch.setattr(contract, "judge",
                        lambda method, params=None: next(it))


def _install_repair(monkeypatch, fn):
    mod = types.ModuleType("json_repair")
    mod.loads = fn  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "json_repair", mod)


_WALK = [
    {"action": "probe_length"}, {"action": "probe_strip"},
    {"action": "probe_fence"}, {"action": "probe_import"},
    {"action": "opener", "opener": "[", "opener_index": 0},
    {"action": "repair"}, {"action": "accept"},
]


def test_caller_verdict_backfill_judged(monkeypatch):
    from src.common.llm_json import parse_llm_json

    _install_repair(monkeypatch, lambda segment: [1])
    # Garbage verdict on empty input: neutral contract refusal,
    # never AssertionError / fallthrough accept.
    _fake_judge(monkeypatch, [{"action": "accept"}] * 20)
    with pytest.raises(contract.LlmJsonContractError):
        parse_llm_json("   ")
    # Raise with unknown/secret source: no KeyError, no echo.
    _fake_judge(monkeypatch, [{"action": "raise", "source": SECRET}])
    with pytest.raises(contract.LlmJsonContractError) as ei:
        parse_llm_json('{"a": 1}')
    assert SECRET not in str(ei.value)
    # Container message never reprs into ValueError.
    _fake_judge(monkeypatch, [{"action": "raise_no_content",
                               "message": {"api_key": SECRET}}])
    with pytest.raises(contract.LlmJsonContractError) as ei:
        parse_llm_json('{"a": 1}')
    assert SECRET not in str(ei.value)
    # Non-mapping verdict.
    _fake_judge(monkeypatch, ["x"])
    with pytest.raises(contract.LlmJsonContractError):
        parse_llm_json('{"a": 1}')
    # Repair accept with no opener in text / scalar repair: the
    # facts say index -1 / not accepted, accept is inconsistent.
    _install_repair(monkeypatch, lambda segment: None)
    _fake_judge(monkeypatch, list(_WALK))
    with pytest.raises(contract.LlmJsonContractError):
        parse_llm_json("no json")
    # Garbage opener / index.
    seq = list(_WALK)
    seq[4] = {"action": "opener", "opener": SECRET, "opener_index": 99}
    _install_repair(monkeypatch, lambda segment: [1])
    _fake_judge(monkeypatch, seq)
    with pytest.raises(contract.LlmJsonContractError) as ei:
        parse_llm_json('{"a": 1}')
    assert SECRET not in str(ei.value)
    # Extra secret key riding a verdict.
    _fake_judge(monkeypatch, [{"action": "probe_length",
                               "api_key": SECRET}])
    with pytest.raises(contract.LlmJsonContractError):
        parse_llm_json('{"a": 1}')


def test_caller_valid_walk_and_evil_str(monkeypatch):
    from src.common.llm_json import parse_llm_json

    _install_repair(monkeypatch, lambda segment: {"a": 1})
    seq = list(_WALK)
    seq[4] = {"action": "opener", "opener": "{", "opener_index": 1}
    # opener_index 1 only reachable after opener 0 misses; use the
    # exact TS walk for object text instead.
    seq = [
        {"action": "probe_length"}, {"action": "probe_strip"},
        {"action": "probe_fence"}, {"action": "probe_import"},
        {"action": "opener", "opener": "[", "opener_index": 0},
        {"action": "opener", "opener": "{", "opener_index": 1},
        {"action": "repair"}, {"action": "accept"},
    ]
    _fake_judge(monkeypatch, list(seq))
    assert parse_llm_json('{"a": 1}') == {"a": 1}

    class Evil(str):
        def strip(self, *a):
            raise RuntimeError(SECRET)

    _fake_judge(monkeypatch, list(seq))
    assert parse_llm_json(Evil('{"a": 1}')) == {"a": 1}


def test_repair_result_shape_judged(monkeypatch):
    from src.common.llm_json import parse_llm_json

    seq = [
        {"action": "probe_length"}, {"action": "probe_strip"},
        {"action": "probe_fence"}, {"action": "probe_import"},
        {"action": "opener", "opener": "[", "opener_index": 0},
        {"action": "repair"},
        {"action": "opener", "opener": "{", "opener_index": 1},
        {"action": "raise_not_json", "message": "模型输出不是合法 JSON"},
    ]
    for bad in ([float("nan")], [float("inf")],
                list(range(200000)), [[[[[[[[[[1]]]]]]]]]] * 1):
        _install_repair(monkeypatch, lambda segment, v=bad: v)
        _fake_judge(monkeypatch, list(seq))
        if isinstance(bad, list) and len(bad) == 1 and isinstance(bad[0], list):
            continue  # shallow nesting is fine; covered below
        with pytest.raises(ValueError):
            parse_llm_json("[1]")
    # Tampered accept after a NaN repair is inconsistent.
    _install_repair(monkeypatch, lambda segment: [float("nan")])
    _fake_judge(monkeypatch, list(_WALK))
    with pytest.raises(contract.LlmJsonContractError):
        parse_llm_json("[1]")
    deep: object = 1
    for _ in range(200):
        deep = [deep]
    _install_repair(monkeypatch, lambda segment: deep)
    _fake_judge(monkeypatch, list(seq))
    with pytest.raises(ValueError):
        parse_llm_json("[1]")


def test_parse_json_object_strict():
    class Evil(str):
        def strip(self, *a):
            raise RuntimeError(SECRET)

    assert parse_json_object(Evil('{"a": 1}')) == {"a": 1}
    assert parse_json_object('{"a": 1, "a": 2}') is None
    assert parse_json_object('{"a": 1e999}') is None
    assert parse_json_object(
        '{"a": [' + ",".join(["1"] * 200000) + "]}") is None
    deep = '{"a": ' + "[" * 200 + "]" * 200 + "}"
    assert parse_json_object(deep) is None
    assert parse_json_object('{"a": [1, 2]}') == {"a": [1, 2]}
    assert parse_json_object('```json\n{"b": 1}\n```') == {"b": 1}
