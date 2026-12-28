"""speech-check-d 2026-12-28: provider/ledger shadow residual."""
import json

import pytest

from src.voice import providers as p


class EvilStr(str):
    def strip(self):
        raise RuntimeError("secret-strip")

    def __eq__(self, other):
        raise RuntimeError("secret-eq")

    __hash__ = str.__hash__


def test_space_one_identity():
    assert p._normalize_space_id("ａlice") == "alice"
    assert p._normalize_space_id("ｇlobal") == ""
    assert p._normalize_space_id(" global ") == ""
    for bad in ("аlice", "null", "alice\u202e", "a" * 100000,
                EvilStr("alice"), {"x": 1}):
        with pytest.raises(ValueError):
            p._normalize_space_id(bad)


def test_provider_kind_and_value_one_identity(monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_TTS_PROVIDER", "ｏpenai")
    assert p.configured_provider("ｔｔｓ") == "openai"
    assert p.configured_provider(EvilStr("tts")) == "local"
    monkeypatch.setenv("JARVIS_VOICE_TTS_PROVIDER", "openai\nX-Evil: 1")
    assert p.configured_provider("tts") == "local"


def test_cloud_config_judged(monkeypatch):
    monkeypatch.setenv(
        "JARVIS_VOICE_OPENAI_BASE_URL",
        "https://user:pass@example.com\nX-Evil: 1")
    monkeypatch.setenv("JARVIS_VOICE_OPENAI_KEY", "sk-test\nX-Evil: 1")
    monkeypatch.setenv("JARVIS_VOICE_TTS_MODEL", "ｔｔｓ-1")
    monkeypatch.setenv("JARVIS_VOICE_STT_MODEL", "whisper-1")
    config = p._cloud_config()
    assert config["base_url"] == ""
    assert config["api_key"] == ""
    assert config["tts_model"] == "tts-1"
    assert config["stt_model"] == "whisper-1"
    monkeypatch.setenv(
        "JARVIS_VOICE_OPENAI_BASE_URL", "http://localhost:1234/v1")
    assert p._cloud_config()["base_url"] == "http://localhost:1234/v1"


def test_ledger_shadow_keys_sum_not_undercount(monkeypatch, tmp_path):
    ledger_file = tmp_path / "spend.json"
    monkeypatch.setenv("JARVIS_VOICE_TTS_SPEND_FILE", str(ledger_file))
    ledger_file.write_text(json.dumps({
        "days": {"2026-12-28": 5, "２０２６-１２-２８": 7,
                 "2026-99-99": 99},
        "ｄays": {"2026-12-28": 3},
        "months": {"２０２６-１２": 11},
        "spaces": {
            "alice": {"days": {"2026-12-28": 5}, "months": {}},
            "ａlice": {"ｄays": {"２０２６-１２-２８": 1}, "months": {}},
            "ｇlobal": {"days": {"2026-12-28": 99}, "months": {}},
        },
    }), encoding="utf-8")
    ledger = p._load_tts_spend()
    assert ledger["days"] == {"2026-12-28": 15.0}
    assert ledger["months"] == {"2026-12": 11.0}
    assert ledger["spaces"] == {
        "alice": {"days": {"2026-12-28": 6.0}, "months": {}}}


def test_settings_shadow_conflict_drops(monkeypatch, tmp_path):
    from src.voice import settings
    path = tmp_path / "voice-settings.json"
    path.write_text(json.dumps({
        "tts_provider": "openai", "ｔｔｓ_provider": "local",
        "stt_provider": "ｏpenai",
    }), encoding="utf-8")
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    assert p._settings_file_providers() == {"stt_provider": "openai"}
