"""Timbre-sweep 2026-12-26: timbre judgement never fails open.

Timbre in this repo is the TTS voice selection (local Kokoro
voice / cloud OpenAI voice) plus the MIDI program-change
instrument byte. The cloud fallback trusted the configured
voice blindly: a blank or junk ``JARVIS_VOICE_TTS_VOICE`` was
sent to the cloud API as-is, and a non-string requested voice
crashed on ``.strip()``. The local provider treated a
whitespace-only voice as a real voice name and rejected it
instead of using the default, unlike the cloud path.
"""


def test_timbre_value_authority():
    from src.common.timbre_value import (
        DEFAULT_CLOUD_VOICE,
        cloud_voice_or_default, program_or_none,
        voice_name_or_default)

    assert DEFAULT_CLOUD_VOICE == "alloy"
    # Known-voice table lives in the TS core (dual333 A).
    assert cloud_voice_or_default("nova", "") == "nova"
    # Requested known voice wins, whitespace trimmed.
    assert cloud_voice_or_default(" nova ", "echo") == "nova"
    # Unknown/blank/junk requested falls back to configured.
    assert cloud_voice_or_default("zm_010", "echo") == "echo"
    assert cloud_voice_or_default("", "echo") == "echo"
    assert cloud_voice_or_default(None, "echo") == "echo"
    assert cloud_voice_or_default(True, "echo") == "echo"
    assert cloud_voice_or_default(float("nan"), "echo") == "echo"
    # Blank/junk configured never reaches the cloud API.
    assert cloud_voice_or_default("", "") == "alloy"
    assert cloud_voice_or_default("", "   ") == "alloy"
    assert cloud_voice_or_default("junk", "also-junk") == "alloy"
    assert cloud_voice_or_default(None, None) == "alloy"
    assert cloud_voice_or_default(123, 456) == "alloy"

    assert voice_name_or_default(" zf_001 ", "zf_001") == "zf_001"
    assert voice_name_or_default("zm_010", "zf_001") == "zm_010"
    for bad in ("", "   ", None, True, 123, float("inf")):
        assert voice_name_or_default(bad, "zf_001") == "zf_001"

    # MIDI program (instrument/timbre) byte: strict 0..127.
    assert program_or_none(0) == 0
    assert program_or_none(127) == 127
    for bad in (-1, 128, True, 1.0, float("nan"), "5", None):
        assert program_or_none(bad) is None


def test_cloud_provider_never_sends_junk_voice(monkeypatch):
    import src.voice.providers as providers

    sent = {}

    class _Resp:
        content = b"wav"

    def fake_post(path, config, **kwargs):
        sent.update(kwargs["json"])
        return _Resp()

    monkeypatch.setattr(providers, "_cloud_post", fake_post)
    monkeypatch.setattr(
        providers, "check_tts_budget", lambda *a, **k: None)
    monkeypatch.setattr(
        providers, "record_tts_spend", lambda *a, **k: None)
    monkeypatch.setattr(
        providers, "_require_cloud_config", lambda: {
            "base_url": "https://example.invalid",
            "api_key": "test", "tts_model": "tts-1",
            "tts_voice": "   ",
        })

    result = providers.OpenAiTtsProvider().synthesize(
        "hello", voice="zm_010")
    assert sent["voice"] == "alloy"
    assert result.voice == "alloy"

    # Non-string voice must not crash on .strip().
    result = providers.OpenAiTtsProvider().synthesize(
        "hello", voice=True)
    assert sent["voice"] == "alloy"
    assert result.voice == "alloy"


def test_local_provider_blank_voice_uses_default(monkeypatch):
    import src.voice.providers as providers

    seen = {}

    def fake_synth(text, voice, speed):
        seen["voice"] = voice
        return "fake-result"

    monkeypatch.setattr(providers, "synthesize_speech", fake_synth)
    for blank in ("", "   ", None, True, 123):
        providers.LocalTtsProvider().synthesize("hello", voice=blank)
        assert seen["voice"] == providers.DEFAULT_VOICE
    providers.LocalTtsProvider().synthesize("hello", voice=" zm_010 ")
    assert seen["voice"] == "zm_010"
