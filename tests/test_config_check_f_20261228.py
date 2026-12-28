"""config-check-f guards: shadow/edge keys, split secret,
garbage-prefix stored entries, numeric truncation, env bidi."""
from src.common import config_value as cv

SPLIT = "s,k-1234567890abcdef"
ENCODED = "&#115;k-1234567890abcdef"


def test_key_shape_edge_padded_injection_refused():
    for bad in [" enabled ", ".enabled", "(enabled)", "enabled,",
                "../enabled", "%65nabled", "&#101;nabled", "conin$",
                "alice:ads.txt", " ", "a..b", "a//b", "enabled;rm",
                "enabled|cat", "enabled?x=1", "(null)", SPLIT, ENCODED,
                "Ｅｎａｂｌｅｄ"]:
        assert cv.key_or_none(bad) is None, bad
    for good in ["ai_provider_type", "jarvis.memory.search",
                 "llama3:8b", "café", "_id", "a/b"]:
        assert cv.key_or_none(good) == good, good


def test_shadow_duplicate_keys_not_second_setting():
    judged = cv.judged_config_mapping(
        {"enabled": False, "Ｅｎａｂｌｅｄ": True, ".hidden": 1,
         " padded ": 2, SPLIT: 3})
    assert judged == {"enabled": False}
    # Case variants are distinct exact keys (ConfigManager keeps
    # upper env name beside its lower alias); shadow spellings
    # in a JSON file are ambiguous and reject the whole file.
    assert cv.judged_config_mapping(
        {"Enabled": True, "enabled": False}) == {
            "Enabled": True, "enabled": False}
    assert cv.parse_json_config_mapping(
        '{"enabled": false, "Ｅｎａｂｌｅｄ": true}') is None
    assert cv.entries_or_none(["alice", "ＡＬＩＣＥ", "Alice"]) == [
        "alice", "Alice"]


def test_stored_entries_garbage_prefix_and_shadow_dedupe():
    assert cv.stored_entries([123] * 5000 + ["alice"]) == ["alice"]
    assert cv.stored_entries(["alice", "ＡＬＩＣＥ", "Alice"]) == [
        "alice", "Alice"]


def test_split_encoded_secret_text_refused_prose_keeps():
    assert cv.text_or_none(SPLIT) is None
    assert cv.text_or_none(ENCODED) is None
    assert cv.text_or_none("100% coverage") == "100% coverage"
    assert cv.text_or_none("fish & chips") == "fish & chips"


def test_numeric_leaf_not_silently_truncated():
    judged = cv.judged_config_mapping({"x": -0.0})
    assert repr(judged["x"]) == "0.0"
    assert cv.judged_config_mapping({"a": 10 ** 400, "b": 1}) == {}
    assert cv.parse_json_config_mapping('{"a": 1e400, "b": 1}') is None
    assert cv.parse_json_config_mapping(
        '{"a": 1' + "0" * 400 + ', "b": 1}') is None
    # Int key beside its string spelling is a second identity.
    assert cv.judged_config_mapping({1: "x", "1": "y"}) == {1: "x"}


def test_env_text_bidi_refused():
    assert cv.judged_env_text("a\u202eb", line=True) is None
    assert cv.judged_env_text("A=1", line=True) == "A=1"
