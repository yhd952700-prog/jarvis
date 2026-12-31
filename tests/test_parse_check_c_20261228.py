"""parse-check-c 20261228 guards: parse residual new shapes.

Probe-proved defects: secret/split-secret/bidi/PUA/surrogate
string values rode parse_result_ok (the llm_json repair accept
face) while keys were judged; entity/percent-encoded and
empty/punctuation-only duplicate keys posed a second identity
beside the bare key; a 500k-key dict scanned ~35s before the
node cap because children were pushed and counted on pop;
missing/extra staged facts still built and verdicted
(input_gate {} read raise_no_content, an extra space_id rode
the IPC params).
"""
from __future__ import annotations

import pytest

from src.common.parse_value import parse_result_ok, parse_verdict_or_none
from src.common.validator_value import parse_json_object
from src.dual_engine.llm_json_judgement import (
    LlmJsonClient,
    LlmJsonContractError,
    build_request,
)

SECRET = "sk-" + "a" * 24
FACTS = {"isinstance_error": False, "is_str": True,
         "strip_error": False, "strip_empty": False}


def test_result_values_secret_and_invisible_refused():
    assert not parse_result_ok({"a": SECRET})
    assert not parse_result_ok({"a": ["s,k-" + "a" * 24]})
    assert not parse_result_ok({"a": "x\u202ey"})
    assert not parse_result_ok({"a": "x\ue000y"})
    assert not parse_result_ok({"a": "\ud800"})
    assert parse_json_object(r'{"a": "\ud800"}') is None
    # Ordinary prose / emoji / multiline keep.
    assert parse_result_ok({"a": "100% coverage", "b": "café ★",
                            "c": "👩\u200d💻", "d": "l1\nl2\t"})


def test_result_key_second_identities_refused():
    assert not parse_result_ok({"a": 1, "&#97;": 2})
    assert not parse_result_ok({"a": 1, "%61": 2})
    assert not parse_result_ok({"a": 1, "%2561": 2})
    assert not parse_result_ok({"": 1, " ": 2})
    assert not parse_result_ok({"-": 1, "_": 2})
    assert parse_json_object('{"-": 1, "_": 2}') is None
    # Single punctuation/empty key and ordinary keys keep.
    assert parse_result_ok({"-": 1, "café": 2, "user_name": 3})
    assert parse_result_ok({"": 1})


def test_result_oversize_containers_refused_bounded():
    assert not parse_result_ok({str(i): 0 for i in range(500_000)})
    assert not parse_result_ok([0] * 2_000_000)
    assert parse_result_ok({"a": [1, 2, 3]})


def test_exact_staged_fact_keys_only():
    assert parse_verdict_or_none(
        "input_gate", {}, {"action": "raise_no_content",
                           "message": "模型没有返回内容"}) is None
    assert parse_verdict_or_none(
        "input_gate", {**FACTS, "evil": 123},
        {"action": "probe_length"}) is None
    assert parse_verdict_or_none(
        "input_gate", {**FACTS, "space_id": "other"},
        {"action": "probe_length"}) is None
    with pytest.raises(LlmJsonContractError):
        build_request("input_gate", "global_legacy", {})
    with pytest.raises(LlmJsonContractError):
        build_request("input_gate", "global_legacy",
                      {**FACTS, "space_id": "other"})
    with pytest.raises(LlmJsonContractError):
        build_request("input_gate", "global_legacy",
                      {**FACTS, "api_key": SECRET})

    def transport(req):  # pragma: no cover - never reached
        return {"ok": True, "result": {"action": "probe_length"}}

    with pytest.raises(LlmJsonContractError):
        LlmJsonClient(transport).call("input_gate", "global_legacy", {})
    # Canonical exact facts still cross.
    assert parse_verdict_or_none(
        "input_gate", FACTS, {"action": "probe_length"}) == {
            "action": "probe_length"}
    assert build_request(
        "input_gate", "global_legacy", FACTS)["params"] == FACTS
