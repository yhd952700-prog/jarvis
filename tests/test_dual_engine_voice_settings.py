"""Dual-engine voice settings core: TS sole authority, fail closed."""
from __future__ import annotations

import json
import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.voice_settings import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.voice_settings as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


@pytest.fixture
def voice_home(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("JARVIS_VAD_MIN_SILENCE_MS", raising=False)
    return tmp_path


def test_load_save_judge_through_ts_core(ts_core, voice_home, monkeypatch):
    from src.voice import settings as voice_settings

    loaded = voice_settings.load_voice_settings()
    assert loaded["min_silence_duration_ms"] == 800
    assert loaded["env_override"]["min_silence_duration_ms"] is False

    saved = voice_settings.save_voice_settings(
        min_silence_duration_ms=600, interrupt_min_ms=200,
        interrupt_cooldown_ms=0)
    assert saved["min_silence_duration_ms"] == 600
    assert voice_settings.vad_min_silence_ms() == 600

    monkeypatch.setenv("JARVIS_VAD_MIN_SILENCE_MS", "1_200")
    loaded = voice_settings.load_voice_settings()
    assert loaded["min_silence_duration_ms"] == 1200
    assert loaded["env_override"]["min_silence_duration_ms"] is True
    monkeypatch.setenv("JARVIS_VAD_MIN_SILENCE_MS", "999")
    assert voice_settings.load_voice_settings()[
        "min_silence_duration_ms"] == 600


def test_stored_quirks_preserved_through_ts_core(ts_core, voice_home):
    from src.voice import settings as voice_settings

    path = voice_home / "voice" / "settings.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({
        "min_silence_duration_ms": 800.0,
        "interrupt_min_ms": 300.0,
        "interrupt_cooldown_ms": True,
    }), encoding="utf-8")
    loaded = voice_settings.load_voice_settings()
    assert loaded["min_silence_duration_ms"] == 800.0
    assert isinstance(loaded["min_silence_duration_ms"], float)
    assert loaded["interrupt_min_ms"] == 300
    assert loaded["interrupt_cooldown_ms"] is True


def test_save_refusals_keep_exact_messages(ts_core, voice_home):
    from src.voice import settings as voice_settings

    with pytest.raises(ValueError, match="静音阈值只能是"):
        voice_settings.save_voice_settings(min_silence_duration_ms=500)
    with pytest.raises(ValueError, match="插话持续时长只能是"):
        voice_settings.save_voice_settings(
            min_silence_duration_ms=800, interrupt_min_ms=99)
    with pytest.raises(ValueError, match="打断冷却只能是"):
        voice_settings.save_voice_settings(
            min_silence_duration_ms=800, interrupt_cooldown_ms=2001)
    assert voice_settings.validate_voice_settings(
        min_silence_duration_ms=500) == "silence"
    assert voice_settings.validate_voice_settings(
        min_silence_duration_ms=800) is None


def test_core_unavailable_fails_closed(voice_home):
    from src.dual_engine.voice_settings import VoiceSettingsClient
    from src.voice import settings as voice_settings

    def dead_transport(request):
        raise RuntimeError("sidecar down")

    client = VoiceSettingsClient(dead_transport)
    with pytest.raises(Exception, match="unavailable"):
        voice_settings.load_voice_settings(client=client)
    with pytest.raises(Exception, match="unavailable"):
        voice_settings.save_voice_settings(
            min_silence_duration_ms=800, client=client)
