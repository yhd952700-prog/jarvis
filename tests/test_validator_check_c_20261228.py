"""Validator-check-c guards (2026-12-28).

Registration: docs/VALIDATOR-CHECK-C-20261228.md
Scope: validator residual new shapes (20261226/b faces not redone).
"""
import pytest

from src.ai import structured_output as so
from src.ai.providers import apply_structured_output
from src.common import validator_value as vv


def _spec(**over):
    base = {"name": "task", "capability": "network_bus",
            "inputs": {"query": "q"}, "depends_on": []}
    base.update(over)
    return base


def test_shadow_schema_never_bypasses_validation():
    # A shadow-spelled properties key silently dropped the whole
    # schema and the unvalidated payload rode as validated.
    for schema in (
            {"ｐｒｏｐｅｒｔｉｅｓ": {"n": {"type": "integer"}}},
            {"properties": {"n": {"type": "integer"}},
             "ｐｒｏｐｅｒｔｉｅｓ": {"m": {"type": "string"}}},
            {"properties": {"n": {"type": "integer",
                                  "ｔｙｐｅ": "string"}}},
            {"properties": {"n": {"type": "integer"}},
             "additionalProperties": False}):
        out = apply_structured_output(
            "openai", schema, '{"n": "evil", "extra": 1}')
        assert "error" in out
    # additionalProperties:false truly enforced, exact schema keeps.
    assert apply_structured_output(
        "openai",
        {"properties": {"n": {"type": "integer"}},
         "additionalProperties": False},
        '{"n": 1}') == {"n": 1}
    # Evil-str type never rides the judged copy.
    class EvilStr(str):
        def __eq__(self, other):
            return True
        __hash__ = str.__hash__
    assert vv.schema_properties_or_none(
        {"properties": {"n": {"type": EvilStr("integer")}}}) is None
    assert vv.value_matches_json_type(1, EvilStr("integer")) is False
    assert vv.value_matches_json_type(1, "integer") is True


def test_encoded_shadow_keys_refused_everywhere():
    # Encoded scope claim rode inputs downstream.
    with pytest.raises(so.PlanValidationError):
        so.validate_plan_payload(
            [_spec(inputs={"space%5fid": "other"})], max_tasks=8,
            expected_space_id="mine")
    spec = so.validate_plan_payload(
        [_spec(inputs={"space%5fid": "mine", "q": 1})], max_tasks=8,
        expected_space_id="mine")[0]
    assert spec.inputs == {"q": 1}
    # Encoded spec key posed a second name row silently dropped.
    with pytest.raises(so.PlanValidationError):
        so.validate_plan_payload(
            [_spec(**{"n&#97;me": "evil"})], max_tasks=8)
    # Encoded/shadow duplicate input keys: one identity, refuse
    # instead of silently dropping / double-riding.
    assert vv.inputs_or_none({"q": 1, "ｑ": 2}) is None
    assert vv.inputs_or_none({"q": 1, "&#113;": 2}) is None
    assert vv.inputs_or_none({"q": 1, "r": 2}) == {"q": 1, "r": 2}


def test_secret_key_synonyms_and_invisible_inputs():
    for key in ("pwd", "passcode", "access_key", "encryption_key",
                "otp", "totp", "pin", "signing_key", "master_key",
                "client_secret", "x-api-key", "my_token",
                "pass&#119;ord", "pass%77ord", "private_key_pem",
                "auth_code", "recovery_code"):
        assert vv.inputs_or_none({key: "v"}) is None, key
    # Ordinary identifiers keep.
    assert vv.inputs_or_none(
        {"author": "a", "token_count": 3, "key_id": "k",
         "monkey": "m", "keyboard": "kb"}) is not None
    # Private-use glyphs split one visual key/value into shadows.
    assert vv.inputs_or_none({"q\ue000": "v"}) is None
    assert vv.inputs_or_none({"q": "a\ue000b"}) is None
    assert vv.inputs_or_none({"q": "café ☕"}) is not None


def test_identity_and_depends_canonical():
    for value in ("alice/bob", "alice\\bob"):
        assert vv.identity_text_or_none(value) is None
        with pytest.raises(so.PlanValidationError):
            so.validate_plan_payload(
                [_spec(assign_to=value)], max_tasks=8)
    assert vv.identity_text_or_none("network-bus") == "network-bus"
    # Numeric dependency spellings are one index identity.
    assert vv.depends_or_none(["007", 7]) == [7]
    assert vv.depends_or_none(["0"]) == [0]
    for value in (["+1"], ["1_000"], ["-1"]):
        assert vv.depends_or_none(value) is None
    assert vv.depends_or_none(["Alice", 0]) == ["Alice", 0]


def test_expected_space_exact_identity():
    class EvilStr(str):
        def strip(self):
            return ""
    assert vv.expected_space_or_none(EvilStr("garbage")) is None
    assert vv.expected_space_or_none(".mine") is None
    assert vv.expected_space_or_none("(mine)") is None
    assert vv.expected_space_or_none("mine") == "mine"
    assert vv.expected_space_or_none("") == ""
    assert vv.expected_space_or_none(None) == ""
