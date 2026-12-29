"""delegate-check-f guards: shadow-duplicate params keys, weaker
params face, -0.0 facts, PUA invisible text, set chain hiding."""
from src.common.delegate_value import (
    delegate_params_or_none, judged_chain, judged_delegate_text,
    judged_params, judged_title)


def test_params_shadow_duplicate_keys_rejected():
    assert judged_params({"a": 1, "ａ": 2}) is None
    assert judged_params({"user_name": "x", "userName": "y"}) is None
    assert judged_params({"space_id": "real", "spaceId": "evil"}) is None
    assert judged_params({"outer": {"a": 1, "ａ": 2}}) is None
    assert judged_params({"user_name": "x", "age": 3}) == {
        "user_name": "x", "age": 3}


def test_params_or_none_same_judgement_as_judged_params():
    assert delegate_params_or_none({"authorization": "v"}) == {}
    assert delegate_params_or_none({"a": 1, "ａ": 2}) is None
    deep = {"a": {"b": {"c": {"d": {"e": {"f": {"g": {"h": 1}}}}}}}}
    assert delegate_params_or_none(deep) is None
    assert delegate_params_or_none({"ok": 1}) == {"ok": 1}


def test_params_negative_zero_normalized():
    out = judged_params({"x": -0.0, "items": [-0.0]})
    assert out == {"x": 0.0, "items": [0.0]}
    assert str(out["x"]) == "0.0" and str(out["items"][0]) == "0.0"


def test_pua_invisible_text_refused():
    assert judged_title("hello\ue000world") is None
    assert judged_delegate_text("hello\ue000world") == ""
    assert judged_title("hello world") == "hello world"
    assert judged_title("café ★") == "café ★"


def test_chain_set_and_case_shadow():
    assert set(judged_chain({"alice", "bob"})) == {"alice", "bob"}
    assert judged_chain(frozenset({"alice"})) == ("alice",)
    assert judged_chain(["alice", "ALICE"]) == ("alice",)
    assert judged_chain(["alice", "bob"]) == ("alice", "bob")
