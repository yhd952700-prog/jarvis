"""voice-check-b guards: wake + voice_tools residual shapes."""
import pytest

S = {"api_key": "SECRET"}


def test_contains_wake_word_garbage():
    from src.voice.wake import contains_wake_word, spot_in_result
    assert contains_wake_word("贾 维 斯") is True
    assert contains_wake_word(S) is False
    assert contains_wake_word(123) is False
    assert contains_wake_word(None) is False
    assert spot_in_result(S) is False


def test_spot_samples_and_wav_garbage():
    from src.voice.wake import spot_samples, spot_wav_file
    assert spot_samples(None) is False
    assert spot_samples(123) is False
    assert spot_samples("abc") is False
    assert spot_samples(S) is False
    with pytest.raises(ValueError):
        spot_wav_file(S)


def test_listening_flag_false_string(monkeypatch):
    from src.voice import wake
    monkeypatch.setattr(wake, "_load_wake_settings",
                        lambda: {"listening_enabled": "false"})
    assert wake.get_listening_enabled() is False
    monkeypatch.setattr(wake, "_load_wake_settings",
                        lambda: {"listening_enabled": True})
    assert wake.get_listening_enabled() is True
    saved = {}
    monkeypatch.setattr(wake, "_load_wake_settings", lambda: {})
    monkeypatch.setattr(wake, "_save_wake_settings", saved.update)
    monkeypatch.setattr(wake, "stop_listener", lambda: True)
    out = wake.set_listening_enabled("false")
    assert out["enabled"] is False
    assert saved.get("listening_enabled") is False


def test_record_wake_source_judged():
    from src.voice import wake
    wake._record_wake(S)
    assert wake._WAKE_EVENTS[-1]["source"] == "mic"
    wake._record_wake("x" * 5000)
    assert len(wake._WAKE_EVENTS[-1]["source"]) <= 64


def test_check_recording_filename_garbage(monkeypatch):
    from src.voice import wake
    monkeypatch.setattr(wake, "_require_kws_available", lambda: None)
    monkeypatch.setattr(wake, "_require_numpy", lambda: object())
    with pytest.raises(ValueError):
        wake.check_recording(b"x" * 10, S)
    with pytest.raises(ValueError):
        wake.check_recording("hello", "a.wav")


def test_voice_tools_garbage(monkeypatch):
    from src.ai.tools import voice_tools as vt
    out = vt.voice_transcribe(S)
    assert out["success"] is False and "SECRET" not in str(out)
    out = vt.voice_transcribe(123)
    assert out["success"] is False
    out = vt.voice_speak("hi", speed=S)
    assert out["success"] is False and "SECRET" not in str(out)
    out = vt.voice_speak(S)
    assert out["success"] is False and "SECRET" not in str(out)
    out = vt.voice_speak("hi", voice=S)
    assert out["success"] is False and "SECRET" not in str(out)
    out = vt.voice_speak("hi", out_path=S)
    assert out["success"] is False and "SECRET" not in str(out)


def test_voice_tools_result_and_exc_judged(monkeypatch, tmp_path):
    from src.ai.tools import voice_tools as vt

    class R:
        wav_bytes = b"RIFF"; voice = S; engine = S
        sample_rate = "x"; estimated_cost_usd = S

    class P:
        def synthesize(self, text, voice, speed, space_id=None):
            return R()
    monkeypatch.setattr(vt, "get_tts_provider", lambda: P())
    monkeypatch.setattr(vt, "data_dir", lambda: tmp_path)
    out = vt.voice_speak("hi")
    assert out["success"] is True
    assert "SECRET" not in str(out)
    assert out["voice"] == "" and out["engine"] == ""
    assert out["sample_rate"] == 0 and out["estimated_cost_usd"] == 0.0

    audio = tmp_path / "a.wav"; audio.write_bytes(b"x")
    def boom(data, name, language):
        raise RuntimeError("boom SECRET")
    monkeypatch.setattr(vt, "transcribe_audio", boom)
    out = vt.voice_transcribe(str(audio), language=S)
    assert out["success"] is False and "SECRET" not in str(out)
