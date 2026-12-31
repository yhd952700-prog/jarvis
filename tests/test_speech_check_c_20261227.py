"""speech-check-c guards: exact/secret/bounded speech residual."""
import pytest

from src.common import speech_value as s
from src.common import voice_shape_value as v

SECRET = "sk-" + "A" * 40
BIDI = "a\u202eb"


class EvilList(list):
    def __iter__(self):
        return iter([SECRET] * 3)

    def __len__(self):
        return 1


class EvilDict(dict):
    def items(self):
        return [(SECRET, SECRET)]


class EvilFloat(float):
    def __float__(self):
        return 999.0


class EvilInt(int):
    def __str__(self):
        return SECRET

    def __float__(self):
        return 999.0


class EvilPath:
    def __fspath__(self):
        return SECRET + "/x.wav"


def test_evil_containers_never_fabricate():
    assert v.similarities_or_empty(EvilList()) == []
    assert v.similarities_or_empty([0.9, EvilFloat(0.1), "x", 2]) == [0.9]
    assert v.providers_or_empty(EvilDict()) == {}
    assert v.providers_or_empty({SECRET: "x", "stt": SECRET}) == {}
    assert v.status_section_or_empty(EvilDict()) == {}
    assert v.evaluations_or_empty(EvilDict()) == {}
    assert v.voice_names_or_empty(EvilList()) == []
    with pytest.raises(ValueError):
        v.enroll_clips_or_raise(EvilList())


def test_identity_and_label_text_judged():
    assert v.principal_or_empty(" alice ") == "alice"
    assert v.principal_or_empty(SECRET) == ""
    assert v.principal_or_empty(BIDI) == ""
    assert v.principal_or_empty("x" * 100000) == ""
    assert v.bounded_text_or_empty(SECRET) == ""
    assert v.bounded_text_or_empty(BIDI) == ""
    assert v.bounded_text_or_empty(" kokoro ") == "kokoro"
    assert v.source_label_or_default(SECRET) == "mic"
    assert v.source_label_or_default(BIDI) == "mic"
    assert len(v.wake_text_or_empty("x" * 100000)) <= 10000
    assert v.wake_text_or_empty(SECRET) == ""


def test_filename_and_inputs_judged():
    assert v.recording_filename_or_default("a.wav") == "a.wav"
    for bad in (EvilPath(), SECRET + ".wav", "x" * 100000, BIDI):
        with pytest.raises(ValueError):
            v.recording_filename_or_default(bad)
    with pytest.raises(ValueError):
        v.language_input_or_raise(SECRET[:32])
    with pytest.raises(ValueError):
        v.language_input_or_raise("zh\u202e")
    assert v.language_input_or_raise("zh") == "zh"
    with pytest.raises(ValueError):
        v.voice_name_input_or_raise(SECRET)
    with pytest.raises(ValueError):
        v.voice_name_input_or_raise(BIDI)
    assert v.voice_name_input_or_raise("zf_xiaoxiao") == "zf_xiaoxiao"


def test_numeric_and_bytes_exact_bounded():
    assert v.cost_or_zero(EvilFloat(1)) == 0.0
    assert v.cost_or_zero(1.5) == 1.5
    with pytest.raises(ValueError):
        v.budget_estimate_or_raise(EvilFloat(1))
    class EvilBytes(bytearray):
        pass

    with pytest.raises(ValueError):
        v.recording_bytes_or_raise(EvilBytes(b"x"))
    assert v.recording_bytes_or_raise(bytearray(b"x")) == b"x"
    with pytest.raises(ValueError):
        v.recording_bytes_or_raise(b"x" * (v.MAX_RECORDING_BYTES + 1))
    assert v.recording_bytes_or_raise(b"x") == b"x"
    with pytest.raises(ValueError):
        v.synth_wav_or_raise(EvilBytes(b"x"))
    assert v.synth_wav_or_raise(bytearray(b"x")) == b"x"


def test_speech_numeric_probe_exact():
    assert s._num_fact(EvilInt(5)) == {"kind": "invalid", "value": None}
    assert s._num_fact(EvilFloat(1)) == {"kind": "invalid", "value": None}
    assert s._num_fact(10 ** 100000) == {"kind": "invalid", "value": None}
    assert s._num_fact(5) == {"kind": "int", "value": "5"}
    assert s._num_fact(1.5) == {"kind": "value", "value": "1.5"}
    # Garbage setting default never crashes / fabricates.
    assert s.setting_seconds_or_default(
        "x", default_ms=EvilFloat(1000), low_ms=0, high_ms=2000) == 0.0


def test_voice_tools_result_and_inputs_judged(tmp_path, monkeypatch):
    from src.ai.tools import voice_tools as vt

    class Res:
        @property
        def text(self):
            return SECRET

        @property
        def language(self):
            raise RuntimeError(SECRET)

        engine = "whisper"
        model = SECRET

    monkeypatch.setattr(vt, "transcribe_audio",
                        lambda data, name, lang: Res())
    audio = tmp_path / "a.wav"
    audio.write_bytes(b"x")
    out = vt.voice_transcribe(str(audio), SECRET[:32])
    assert SECRET not in repr(out)
    assert out["success"] is False
    out = vt.voice_transcribe(str(audio), "zh")
    assert SECRET not in repr(out)
    assert out["success"] is True

    big = tmp_path / "big.wav"
    with open(big, "wb") as fh:
        fh.truncate(v.MAX_RECORDING_BYTES + 1)
    called = []
    monkeypatch.setattr(
        vt, "transcribe_audio",
        lambda *a: called.append(a) or Res())
    assert vt.voice_transcribe(str(big))["success"] is False
    assert called == []

    assert vt.voice_speak("x" * 200001)["success"] is False
    assert vt.voice_speak("hi", voice=SECRET)["success"] is False
