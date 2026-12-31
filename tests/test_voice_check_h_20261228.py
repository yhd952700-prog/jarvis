"""voice-check-h guards: giant-int, split-secret/shadow text,
case-shadow keys, encoded identity, sensitive synonyms, segment cap."""
import math

import pytest

from src.common import voice_shape_value as v

SPLIT = "s.k-" + "A" * 24


def test_giant_int_never_crashes_numeric_judgement():
    assert v.similarities_or_empty([10 ** 400, 0.5]) == [0.5]
    assert v.cost_or_zero(10 ** 400) == 0.0
    with pytest.raises(ValueError):
        v.budget_estimate_or_raise(10 ** 400)
    with pytest.raises(ValueError):
        v.turn_bounds_or_raise(0, 10 ** 400)

    class Seg:
        text = "hi"
        start = 0
        end = 10 ** 400
        speaker = 0

    with pytest.raises(ValueError):
        v.segment_shape_or_raise(Seg())
    # Legit roads keep.
    assert v.cost_or_zero(1.5) == 1.5
    assert v.turn_bounds_or_raise(0, 2) == (0.0, 2.0)


def test_split_secret_and_shadow_text_refused():
    for bad in (SPLIT, "ghp/" + "A" * 24, "́hello",
                "hel͏lo", "helㅤlo", "hel￼lo"):
        assert v.wake_text_or_empty(bad) == "", repr(bad)
        assert v.bounded_text_or_empty(bad, 256) == "", repr(bad)
        assert v.result_text_or_empty(bad) == "", repr(bad)
        with pytest.raises(ValueError):
            v.speech_text_or_raise(bad)
    # café / Chinese / emoji ZWJ / multiline keep.
    assert v.speech_text_or_raise("café 你好") == "café 你好"
    assert v.bounded_text_or_empty("家庭👨‍👩‍👧", 256) == "家庭👨‍👩‍👧"
    assert v.result_text_or_empty("line1\nline2") == "line1\nline2"


def test_case_shadow_keys_conflict_drop():
    assert v.providers_or_empty(
        {"tts": "local", "TTS": "openai"}) == {}
    assert v.providers_or_empty({"tts": "local"}) == {"tts": "local"}
    assert v.status_section_or_empty(
        {"ready": True, "Ready": False}) == {}
    assert v.status_section_or_empty({"ready": True}) == {"ready": True}
    assert v.evaluations_or_empty(
        {"tts": {"spent": 1}, "TTS": {"spent": 2}}) == {}
    assert v.voice_names_or_empty(
        ["Alice", "alice", "ALICE", "bob"]) == ["Alice", "bob"]
    # Uppercase settings key is the same setting, not ignored.
    assert v.provider_settings_or_empty(
        {"STT_PROVIDER": "openai"}) == {"stt_provider": "openai"}
    assert v.provider_settings_or_empty(
        {"stt_provider": "local",
         "STT_PROVIDER": "openai"}) == {}


def test_encoded_identity_and_sensitive_synonyms():
    for bad in ("alice%40example.com", "alice%2fbob", "%61lice"):
        assert v.principal_or_empty(bad) == "", bad
    assert v.gateway_space_or_none("team%2fother") is None
    assert v.voice_names_or_empty(["alice%2fbob", "alice"]) == ["alice"]
    # Bare percent without hex pair keeps.
    assert v.principal_or_empty("100% sure") == "100% sure"
    section = v.status_section_or_empty({
        "csrf": "abc123", "jwt": "abc123", "signature": "abc123",
        "author": "alice", "ready": True})
    assert section == {"author": "alice", "ready": True}


def test_segment_text_bounded_before_scan():
    class Seg:
        text = "x" * 50000
        start = 0.0
        end = 1.0
        speaker = 0

    with pytest.raises(ValueError):
        v.segment_shape_or_raise(Seg())
    Seg.text = "正常一段"
    v.segment_shape_or_raise(Seg())
    assert math.copysign(1.0, v.cost_or_zero(-0.0)) == 1.0
