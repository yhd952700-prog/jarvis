"""FunASR status entry guard, Hughes 2026-12-30 batch 12."""
import sys

from src.common.funasr_status import (
    PINNED_VERSION, PRESET_ARGS, funasr_status)


def test_funasr_status_shape_pinned_no_asr():
    out = funasr_status()
    assert out["provider"] == "funasr"
    assert out["pinned_version"] == PINNED_VERSION == "1.5.0"
    assert out["licence"] == "MIT"
    assert f"funasr=={PINNED_VERSION}" in PRESET_ARGS
    assert out["runs_asr"] is False
    assert out["bundled"] is False
    assert isinstance(out["installed"], bool)
    assert "funasr" not in sys.modules


def test_funasr_status_note_honest_dev_only():
    out = funasr_status()
    assert "approval" in out["note"]
    assert "not bundled" in out["note"]
    assert "faster-whisper" in out["note"]
