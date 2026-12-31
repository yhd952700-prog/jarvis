"""context-check-e guards: shadow identity, sensitive, consistency."""
import math

from src.ai.personal_context import Preference, UserProfile
from src.common import context_value as cv


def test_text_identity_canonical_and_shadow_refused():
    assert cv.judged_text_or_none("Ａｌｉｃｅ", 256) == "Alice"
    assert cv.judged_text_or_none("alice\u00a0\u00a0smith", 256) \
        == "alice smith"
    assert cv.judged_text_or_none("\u0430dmin", 256) is None
    assert cv.judged_text_or_none("sk-|" + "A" * 32, 256) is None
    assert cv.judged_text_or_none("caf\u00e9", 256) == "caf\u00e9"
    assert cv.judged_text_or_none("gpt-5.1", 256) == "gpt-5.1"
    profile = UserProfile(
        principal_id="alice",
        facts={"Ａ": 1, "A": 2},
        interests=["Ａ", "A"],
        relationships={"Ｂｏｂ": "r1", "Bob": "r2"})
    out = profile.to_dict()
    assert out["facts"] == {"A": 1}
    assert out["interests"] == ["A"]
    assert out["relationships"] == {"Bob": "r1"}
    assert Preference(key="k", value="v",
                      source="ｅｘｐｌｉｃｉｔ").to_dict()["source"] \
        == "explicit"


def test_principal_and_bounded_shadow_refused():
    assert cv.judged_principal_id("Ａｌｉｃｅ") == "Alice"
    assert cv.bounded_id("Ｓｐａｃｅ１") == "Space1"
    assert cv.bounded_id("my\u00a0space") == "my space"
    for bad in ("\u0430lice", "alice\u2800", "alice\ufdd0", "!!!",
                "ｒｏｌｅ：admin", "global_legacy",
                "ｇｌｏｂａｌ＿ｌｅｇａｃｙ", "__unassigned__"):
        assert cv.judged_principal_id(bad) == "", bad
        assert cv.bounded_id(bad) == "", bad
    assert cv.bounded_id("human:alice") == ""
    assert cv.judged_principal_id("caf\u00e9") == "caf\u00e9"
    assert cv.judged_principal_id("用户") == "用户"
    assert cv.bounded_id("★") == "★"


def test_channel_shadow_vocabulary_reads_true():
    assert cv.judged_channel("ｌａｎ") == "lan"
    assert cv.judged_channel("lan\u200b") == "lan"
    assert cv.judged_channel("ＬＡＮ") == "lan"
    assert cv.judged_channel("l\u0430n") == "lan"
    assert cv.judged_channel("ｌｏｃａｌ") == "local"
    assert cv.judged_channel("banana") == "local"
    assert cv.judged_device_id("Ｄｅｖ１") == "Dev1"


def test_profile_value_canonical_dup_and_sensitive():
    judged = cv.judged_profile_value({
        "ａ": "1", "a": "2",
        "passphrase": "x", "pin": "1234", "jwt": "x",
        "seed": "x", "mnemonic": "x", "private_key": "x",
        "api key": "x", "pass word": "x",
        "author": "me", "ok": "y"})
    assert judged == {"a": "1", "author": "me", "ok": "y"}
    # Space keys are non-token keys for the log authority;
    # neither spelling rides, second never wins.
    assert cv.judged_profile_value({"a\u00a0b": "1", "a b": "2"}) == {}
    assert cv.judged_profile_value({"a\u2800": "1", "a": "2"}) \
        == {"a": "2"}


def test_profile_value_evil_key_and_numbers():
    class EvilStr(str):
        def __eq__(self, other):
            raise AssertionError("evil eq ran")

        def __hash__(self):
            return hash("a")

    evil = {}
    dict.__setitem__(evil, EvilStr("a"), "1")
    dict.__setitem__(evil, "ok", "2")
    assert cv.judged_profile_value(evil) == {"ok": "2"}
    judged = cv.judged_profile_value({"x": -0.0, "y": 1e308})
    assert judged["x"] == 0.0
    assert math.copysign(1, judged["x"]) == 1
    assert judged["y"] is None
    assert cv.judged_profile_value(-0.0) == 0.0
    assert math.copysign(1, cv.judged_profile_value(-0.0)) == 1
    assert cv.render_profile_value(-0.0) == "0.0"
    epoch = cv.judged_epoch(-0.0)
    assert epoch == 0.0 and math.copysign(1, epoch) == 1


def test_original_times_exact_and_profile_consistency():
    assert cv.original_entry_times_ok(
        {"created_at": 10 ** 400, "expires_at": 10 ** 400 + 1}) is False

    class EvilFloat(float):
        def __float__(self):
            raise AssertionError("evil float ran")

    assert cv.original_entry_times_ok(
        {"created_at": EvilFloat(1), "expires_at": 100}) in (True, False)
    assert cv.original_entry_times_ok(
        {"created_at": 100, "expires_at": 200}) is True
    out = UserProfile(principal_id="alice", created_at=2000,
                      updated_at=1000).to_dict()
    assert out["created_at"] == 2000.0
    assert out["updated_at"] == 2000.0
