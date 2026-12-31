"""approval-check-k guards: private-use / unassigned / invisible
filler shadow spellings and decision payload -0.0 / nested
invisible keys not judged in a-i."""
import math

from src.common.approval_value import (
    INVALID_IDENTITY, action_or_none, approval_id_or_none,
    binding_record_or_none, clean_stored_subject,
    decision_extra_or_none, exact_token_or_empty,
    identity_or_invalid, presentation_text_or_empty,
    rule_record_or_none, scope_is_valid, space_id_or_none,
    subject_or_none, targets_or_none)

PUA = "\ue000"
CN = "\u0378"
FILLERS = "\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5"


def test_private_use_unassigned_refused_every_face():
    for bad in (PUA, CN):
        assert subject_or_none(f"pay {bad} now") is None
        assert action_or_none(f"run {bad} thing") is None
        assert identity_or_invalid(f"alice{bad}") == INVALID_IDENTITY
        assert space_id_or_none(f"ops{bad}") is None
        assert approval_id_or_none(f"req{bad}") is None
        assert targets_or_none([f"file{bad}.txt"]) is None
        assert exact_token_or_empty(f"kind{bad}") == ""
        assert clean_stored_subject(f"pay {bad}") == ""
        assert presentation_text_or_empty(f"pay {bad}") == ""
        assert binding_record_or_none({
            "kind": f"pay{bad}", "fingerprint": "abc123",
            "expires_at": 4102444800}) is None
        rule = rule_record_or_none({
            "rule_id": "r1", "fingerprint": "abc123",
            "title": f"pay {bad}"})
        assert rule is not None and rule["title"] == ""
        assert not scope_is_valid(
            {"operation": f"pay {bad}", "targets": []})


def test_invisible_fillers_refused():
    for filler in FILLERS:
        assert subject_or_none(f"pay{filler}now") is None, repr(filler)
        assert identity_or_invalid(
            f"alice{filler}") == INVALID_IDENTITY, repr(filler)
        assert targets_or_none([f"file{filler}.txt"]) is None
    # a braille-blank-only subject has no visible substance
    assert subject_or_none("\u2800") is None
    # legitimate text keeps: café/Chinese/emoji/braille letters
    assert subject_or_none("café 付款 ✅") == "café 付款 ✅"
    assert subject_or_none("⠁⠃") == "⠁⠃"
    assert identity_or_invalid("叶宏达") == "叶宏达"
    assert action_or_none("deploy 👨‍👩‍👧 now") is not None


def test_decision_extra_invisible_and_negative_zero():
    # nested invisible key was silently dropped, executing a
    # smaller payload than built; refuse the whole建单
    assert decision_extra_or_none({"x": {f"y{PUA}": 1}}) is None
    assert decision_extra_or_none({"x": f"hi{PUA}"}) is None
    assert decision_extra_or_none({"x": ["hi\u3164"]}) is None
    assert decision_extra_or_none({"x": {"y": f"hi{CN}"}}) is None
    # -0.0 is a second zero in the executed payload; one zero
    out = decision_extra_or_none({"x": -0.0, "y": {"z": [-0.0]}})
    assert out is not None
    assert math.copysign(1.0, out["x"]) == 1.0
    assert math.copysign(1.0, out["y"]["z"][0]) == 1.0
    assert decision_extra_or_none({"x": "café ✅"}) == {"x": "café ✅"}
