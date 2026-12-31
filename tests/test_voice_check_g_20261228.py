"""voice-check-g guards: namespace/alias identity, filename, shadow text."""
import math

import pytest

from src.common import voice_shape_value as v

SECRET = "sk-" + "A" * 28


def test_principal_namespace_and_alias_refused():
    assert v.principal_or_empty("alice") == "alice"
    assert v.principal_or_empty("alice bob") == "alice bob"
    assert v.principal_or_empty("alice@example.com") == "alice@example.com"
    assert v.principal_or_empty("café") == "café"
    assert v.principal_or_empty("小明") == "小明"
    for bad in ("agent:alice", "bot:alice", "space:alice",
                "company:alice", "system:alice", "human/alice",
                "CON", "con.txt", "nul", "COM1", "alice.", "alice:ads",
                "a/b", "../alice", "alice\u20d0", "alice\ue000"):
        assert v.principal_or_empty(bad) == "", bad


def test_space_namespace_and_alias_refused():
    assert v.gateway_space_or_none("") == ""
    assert v.gateway_space_or_none("global") == ""
    assert v.gateway_space_or_none("ｇｌｏｂａｌ") == ""
    assert v.gateway_space_or_none("space-1") == "space-1"
    assert v.gateway_space_or_none("小明空间") == "小明空间"
    for bad in ("agent:x", "space:x", "null", "CON", "con.txt",
                "a/b", "../x", "alice.", "alice:ads", "x\u20d0"):
        assert v.gateway_space_or_none(bad) is None, bad
        with pytest.raises(ValueError):
            v.space_id_or_raise(bad)


def test_recording_filename_one_component():
    assert v.recording_filename_or_default("a.wav") == "a.wav"
    assert v.recording_filename_or_default("my recording.wav") == \
        "my recording.wav"
    assert v.recording_filename_or_default("报告.wav") == "报告.wav"
    for bad in ("../x.wav", "dir/x.wav", "/etc/passwd", "CON.wav",
                "nul", "x.wav:ads", "x.wav.", "a\u20d0.wav",
                "a\ue000.wav", "C:\\x.wav"):
        with pytest.raises(ValueError):
            v.recording_filename_or_default(bad)


def test_label_shadow_and_reserved_voice_source():
    assert v.label_or_empty("engine") == "engine"
    assert v.label_or_empty("eng\u20d0ine") == ""
    assert v.label_or_empty("eng\ue000ine") == ""
    assert v.voice_names_or_empty(["alice", "alice\u20d0"]) == ["alice"]
    for bad in ("null", "none", "undefined", "n/a", "global_legacy"):
        with pytest.raises(ValueError):
            v.voice_name_input_or_raise(bad)
        assert v.source_label_or_default(bad) == "mic"
        assert v.header_label_or_unknown(bad) == "unknown"
    assert v.voice_name_input_or_raise("zf_xiaoxiao") == "zf_xiaoxiao"
    assert v.source_label_or_default("headset") == "headset"


def test_segment_and_speech_secret_bidi_refused():
    class Seg:
        text = "hello"
        start = 0.0
        end = 1.0
        speaker = 0

    v.segment_shape_or_raise(Seg())
    for bad_text in (SECRET, "hi\u202eevil", "hi\u20d0", "hi\ue000"):
        segment = Seg()
        segment.text = bad_text
        with pytest.raises(ValueError):
            v.segment_shape_or_raise(segment)
        with pytest.raises(ValueError):
            v.speech_text_or_raise(bad_text)
    assert v.speech_text_or_raise("line1\nline2") == "line1\nline2"
    assert v.wake_text_or_empty("jarvis\u20d0") == ""
    assert v.bounded_text_or_empty("hi\ue000", 100) == ""
    segment = Seg()
    segment.end = math.inf
    with pytest.raises(ValueError):
        v.segment_shape_or_raise(segment)
    # ci35: subtitle path delegates nan/inf to the TS core
    # (OverflowError contract); strict default above stands.
    v.segment_shape_or_raise(segment, allow_nonfinite=True)
    start, end = v.turn_bounds_or_raise(-0.0, 1)
    assert math.copysign(1.0, start) == 1.0 and end == 1.0
