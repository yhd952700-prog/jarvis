"""sherpa-onnx status entry guard, Hughes 2026-12-30 batch 4."""
import sys

from src.voice.sherpa_probe import sherpa_status


def test_sherpa_status_shape_no_native_import():
    out = sherpa_status()
    assert out["provider"] == "sherpa-onnx"
    assert isinstance(out["installed"], bool)
    assert "sherpa_onnx" not in sys.modules or out["installed"]
    if out["installed"]:
        assert out["sdk_version"]
    else:
        assert out["sdk_version"] is None


def test_sherpa_status_note_honest():
    out = sherpa_status()
    assert "wake" in out["note"]
