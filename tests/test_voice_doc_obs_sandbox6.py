"""whisper.cpp status entry guard, Hughes 2026-12-30 batch 6."""
import sys

from src.common.whisper_cpp_status import whisper_cpp_status


def test_whisper_cpp_status_shape_no_import():
    out = whisper_cpp_status()
    assert out["provider"] == "whisper.cpp"
    assert isinstance(out["installed"], bool)
    assert isinstance(out["binary_present"], bool)
    assert "pywhispercpp" not in sys.modules or out["installed"]
    if out["installed"]:
        assert out["sdk_version"]
    else:
        assert out["sdk_version"] is None


def test_whisper_cpp_status_note_honest_fallback():
    out = whisper_cpp_status()
    assert "fallback" in out["note"]
    assert "faster-whisper" in out["note"]
