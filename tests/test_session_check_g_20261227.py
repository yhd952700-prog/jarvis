"""Session check g: secret-shaped identity/label/preview/params,
bounded epoch/timeout, lifecycle verdict exact phase/text_len,
token-set allowed exact shapes, command bidi."""
from src.common.session_value import (
    lifecycle_verdict_or_none, principal_kind_or_unknown,
    scope_reason_or_none, session_command_or_none,
    session_epoch_or_none, session_header_text_or_none,
    session_id_or_none, session_label_or_none,
    session_lookup_key_or_none, session_params_or_none,
    session_preview_or_none, session_reason_clean,
    session_text_clean, session_timeout_or_none,
    session_token_set_clean, session_token_set_or_none)

SECRET = "sk-proj-" + "A" * 40


class EvilEq:
    def __eq__(self, other):
        raise RuntimeError(SECRET)


class EvilStr(str):
    def __eq__(self, other):
        return True
    def __hash__(self):
        return 1


def test_secret_shaped_identity_and_text_refused():
    assert session_id_or_none(SECRET) is None
    assert session_lookup_key_or_none(SECRET) is None
    assert principal_kind_or_unknown(SECRET) == "unknown"
    assert session_label_or_none("key " + SECRET, 200) is None
    assert session_preview_or_none("hi " + SECRET) is None
    assert session_reason_clean("bye " + SECRET) == ""
    assert scope_reason_or_none(SECRET) is None
    assert session_text_clean("ua " + SECRET, 200) == ""
    assert session_header_text_or_none(SECRET, 200) is None
    assert session_token_set_or_none([SECRET]) is None
    assert session_token_set_clean([SECRET, "prompt"]) == frozenset({"prompt"})
    # legit still passes
    assert session_id_or_none("bot-1") == "bot-1"
    assert session_label_or_none("hello", 200) == "hello"
    assert session_preview_or_none("do the thing") == "do the thing"


def test_params_secret_value_and_bidi_refused():
    assert session_params_or_none({"note": "x " + SECRET}) is None
    assert session_params_or_none({"nested": {"note": SECRET}}) is None
    assert session_params_or_none({"items": [SECRET]}) is None
    assert session_params_or_none({SECRET: "x"}) is None
    assert session_params_or_none({"a": "x\u202ey"}) is None
    assert session_params_or_none({"a": "x\x00y"}) is None
    # secret-named keys keep shape so auth can drop / desktop can
    # forbid by name (existing contracts, session-check-f)
    assert session_params_or_none({"api_key": SECRET}) == {"api_key": SECRET}
    assert session_params_or_none({"text": "line1\nline2\tok"}) == {
        "text": "line1\nline2\tok"}
    # long-token scan must not hang, secret still caught
    assert session_params_or_none({"a": "x" * 100000}) is not None
    assert session_params_or_none(
        {"a": "x" * 5000 + " " + SECRET}) is None


def test_epoch_and_timeout_bounded():
    assert session_epoch_or_none(4102444800) == 4102444800.0
    assert session_epoch_or_none(4102444801) is None
    assert session_epoch_or_none(1e308) is None
    assert session_timeout_or_none(
        None, default=1e308, low=0, high=1e308) is None
    assert session_timeout_or_none(
        5, default=-5, low=-10, high=-1) is None
    assert session_timeout_or_none(
        5, default=30, low=-1, high=300) is None
    assert session_timeout_or_none(5, default=30, low=1, high=300) == 5.0


def test_lifecycle_verdict_exact_phase_and_text_len():
    assert lifecycle_verdict_or_none(
        EvilStr("x"), {"action": "enabled", "enabled": True}) is None
    assert lifecycle_verdict_or_none(
        "enabled", {"action": EvilStr("x"), "enabled": True}) is None
    assert lifecycle_verdict_or_none(
        "clean_label", {"action": "clean", "segments": [[0, 5]]},
        text_len="banana") is None
    assert lifecycle_verdict_or_none(
        "clean_label", {"action": "clean", "segments": [[0, 5]]},
        text_len=10 ** 30) is None
    assert lifecycle_verdict_or_none(
        "clean_label", {"action": "clean", "segments": [[0, 5]]},
        text_len=True) is None
    assert lifecycle_verdict_or_none(
        "clean_label", {"action": "clean", "segments": [[0, 5]]},
        text_len=-1) is None
    # overlapping / out-of-order segments are garbage verdicts
    assert lifecycle_verdict_or_none(
        "clean_label", {"action": "clean", "segments": [[0, 5], [3, 8]]},
        text_len=20) is None
    assert lifecycle_verdict_or_none(
        "clean_label", {"action": "clean", "segments": [[5, 8], [0, 3]]},
        text_len=20) is None
    assert lifecycle_verdict_or_none(
        "clean_label", {"action": "clean", "segments": [[0, 5], [-1, -1]]},
        text_len=20) == {"action": "clean", "segments": [[0, 5], [-1, -1]]}
    assert lifecycle_verdict_or_none(
        "enabled", {"action": "enabled", "enabled": True}) == {
            "action": "enabled", "enabled": True}


def test_token_set_allowed_exact_and_command_bidi():
    assert session_token_set_or_none(
        ["prompt"], allowed=[EvilEq()]) is None
    assert session_token_set_or_none(
        ["prompt"], allowed=["x"] * 100000) is None
    assert session_token_set_or_none(
        ["prompt"], allowed=[EvilStr("prompt")]) is None
    assert session_token_set_or_none(
        ["prompt"], allowed=["prompt", "click"]) == frozenset({"prompt"})
    assert session_command_or_none(["agent", "a\u202eb"]) is None
    assert session_command_or_none(["agent", "--flag"]) == ("agent", "--flag")
