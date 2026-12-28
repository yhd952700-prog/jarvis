"""Session check i guards (2026-12-27): shadow/invisible shapes.

Fullwidth/NFD spellings were second session/bot/token identities
beside the canonical one, a space-split secret rode label/preview/
params/text past the exact scan, noncharacters rode text faces,
params kept canonical-duplicate and shadow secret-named keys, and
an evil verdict key ran its eq hook.  Legitimate Chinese ids,
accented labels and normal params/command keep working.
"""
from src.common import session_value as sv

SPLIT = "sk- " + "A" * 40


def test_identity_canonical_one_spelling():
    assert sv.session_id_or_none("ａｌｉｃｅ-a1") == "alice-a1"
    assert sv.session_id_or_none("cafe\u0301-a1") == \
        sv.session_id_or_none("café-a1") == "café-a1"
    assert sv.session_id_or_none("员工-a1") == "员工-a1"
    assert sv.principal_kind_or_unknown("ｈｕｍａｎ") == "human"
    assert sv.principal_kind_or_unknown("human\u200b") == "human"
    assert sv.session_token_set_or_none(
        ["ｐｒｏｍｐｔ"], allowed=["prompt"]) == frozenset({"prompt"})
    assert sv.session_token_set_clean(["ｐｒｏｍｐｔ"]) == \
        frozenset({"prompt"})
    assert sv.session_lookup_key_or_none("ａｂｃ-1") == "abc-1"
    assert sv.secret_names_or_none(["ＡＰＩ_ＫＥＹ", "api_key"]) == \
        ["API_KEY"]


def test_label_preview_text_split_secret_and_noncharacter():
    assert sv.session_label_or_none("x " + SPLIT, 1000) is None
    assert sv.session_preview_or_none("hi " + SPLIT) is None
    assert sv.session_text_clean("x " + SPLIT, 1000) == ""
    assert sv.session_label_or_none("a\ufdd0b", 100) is None
    assert sv.session_label_or_none("a\u2028b", 100) is None
    assert sv.session_preview_or_none("a\ufdd0b") is None
    assert sv.session_text_clean("a\ufdd0b", 100) == ""
    # Label identity canonical: NBSP/NFD/space runs are one label.
    assert sv.session_label_or_none("a\u00a0  b", 100) == "a b"
    assert sv.session_label_or_none("cafe\u0301", 100) == "café"
    assert sv.session_label_or_none("\u0301\u0301", 100) is None
    assert sv.session_label_or_none("café 员工", 100) == "café 员工"


def test_params_canonical_keys_and_values():
    assert sv.session_params_or_none(
        {"café": 1, "cafe\u0301": 2}) == {"café": 1}
    assert sv.session_params_or_none(
        {"a b": 1, "a\u00a0b": 2}) == {"a b": 1}
    # Shadow secret-named keys evade drop-by-name consumers.
    assert sv.session_params_or_none(
        {"ｐａｓｓｗｏｒｄ": "hunter2"}) is None or \
        sv.session_params_or_none(
            {"ｐａｓｓｗｏｒｄ": "hunter2"}) == {"password": "hunter2"}
    assert sv.session_params_or_none({"pass word": "hunter2"}) is None
    assert sv.session_params_or_none({"note": SPLIT}) is None
    assert sv.session_params_or_none({"note": "a\ufdd0b"}) is None
    assert sv.session_params_or_none({"note": "a\u2028b"}) is None
    assert sv.session_params_or_none({"\u0301": 1}) is None
    got = sv.session_params_or_none({"x": -0.0, "note": "café ok"})
    assert got == {"x": 0.0, "note": "café ok"}
    assert str(got["x"]) == "0.0"


def test_command_epoch_lifecycle_shadow():
    assert sv.session_command_or_none(["run", "a\ufdd0b"]) is None
    assert sv.session_command_or_none(["run", "a\u2028b"]) is None
    assert sv.session_command_or_none(["run", "--flag"]) == \
        ("run", "--flag")
    assert str(sv.session_epoch_or_none(-0.0)) == "0.0"

    class Evil(str):
        def __eq__(self, other):
            raise AssertionError("evil eq ran")

        def __hash__(self):
            return hash("action")

    assert sv.lifecycle_verdict_or_none(
        "enabled", {Evil("action"): "enabled",
                    "enabled": True}) is None
    assert sv.lifecycle_verdict_or_none(
        "x", {"action": "raise",
              "source": "ｓｏｕｒｃｅ"}) == \
        {"action": "raise", "source": "source"}
    assert sv.lifecycle_verdict_or_none(
        "enabled", {"action": "enabled", "enabled": True}) == \
        {"action": "enabled", "enabled": True}
