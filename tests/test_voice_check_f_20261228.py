"""voice-check-f guards: shadow identity / single-line labels."""
import math

import pytest

from src.common import voice_shape_value as v


def test_principal_one_identity_reserved_refused():
    assert v.principal_or_empty("ａｌｉｃｅ") == "alice"
    assert v.principal_or_empty(" alice ") == "alice"
    assert v.principal_or_empty("café") == "café"
    assert v.principal_or_empty("小明") == "小明"
    for bad in ("аlice", "null", "ｎｕｌｌ", "global_legacy",
                "role:admin", "alice\nbob", "alice\tbob", "none"):
        assert v.principal_or_empty(bad) == "", bad


def test_single_line_labels_no_header_injection():
    assert v.header_label_or_unknown("zh\nX-Evil: 1") == "unknown"
    assert v.header_label_or_unknown("zh\tX") == "unknown"
    assert v.header_label_or_unknown("ｅｄｇｅ") == "edge"
    assert v.label_or_empty("a\nb") == ""
    assert v.label_or_empty("ｅｎｇｉｎｅ") == "engine"
    assert v.source_label_or_default("mic\nx") == "mic"
    assert v.source_label_or_default("ｍｉｃ") == "mic"
    assert v.error_text_or_neutral("a\nb", "neutral") == "neutral"
    # multiline transcript text keeps its road
    assert v.bounded_text_or_empty("line1\nline2", 100) == "line1\nline2"
    assert v.bounded_text_or_empty("a\u202eb", 100) == ""


def test_shadow_duplicate_keys_conflict_dropped():
    assert v.providers_or_empty(
        {"tts": "local", "ｔｔｓ": "cloud"}) == {}
    assert v.providers_or_empty({"tts": "local"}) == {"tts": "local"}
    out = v.status_section_or_empty(
        {"ready": True, "ｒｅａｄｙ": False, "x": -0.0,
         "nested": {"a": 1, "ａ": 2}})
    assert "ready" not in out and out["nested"] == {}
    assert math.copysign(1.0, out["x"]) == 1.0
    assert v.evaluations_or_empty(
        {"a": {"status": "ok"}, "ａ": {"status": "bad"}}) == {}
    assert v.voice_names_or_empty(
        ["alice", "ａｌｉｃｅ", " alice ", "аlice", "café"]) == [
        "alice", "café"]


def test_voice_name_and_speech_text_shapes():
    assert v.voice_name_input_or_raise("ａｌｉｃｅ") == "alice"
    assert v.voice_name_input_or_raise("") == ""
    assert v.voice_name_input_or_raise("zf_xiaoxiao") == "zf_xiaoxiao"
    for bad in ("a\nb", "аlice"):
        with pytest.raises(ValueError):
            v.voice_name_input_or_raise(bad)
    assert v.speech_text_or_raise("line1\nline2") == "line1\nline2"
    for bad in ("hi\u202eevil", "a\x00b"):
        with pytest.raises(ValueError):
            v.speech_text_or_raise(bad)
    assert v.wake_text_or_empty("ｈｅｙ ｊａｒｖｉｓ") == "hey jarvis"
    with pytest.raises(ValueError):
        v.recording_filename_or_default("a\nb.wav")


def test_numeric_second_zero_and_huge_cost():
    sims = v.similarities_or_empty([-0.0, 0.5])
    assert math.copysign(1.0, sims[0]) == 1.0
    assert math.copysign(1.0, v.cost_or_zero(-0.0)) == 1.0
    assert v.cost_or_zero(1e308) == 0.0
    assert math.copysign(1.0, v.budget_estimate_or_raise(-0.0)) == 1.0
    with pytest.raises(ValueError):
        v.budget_estimate_or_raise(1e308)
