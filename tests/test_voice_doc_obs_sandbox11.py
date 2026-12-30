"""PaddleOCR status entry guard, Hughes 2026-12-30 batch 11."""
import sys

from src.common.paddleocr_status import (
    PINNED_VERSION, PRESET_ARGS, paddleocr_status)


def test_paddleocr_status_shape_pinned_no_ocr():
    out = paddleocr_status()
    assert out["provider"] == "paddleocr"
    assert out["pinned_version"] == PINNED_VERSION == "3.8.0"
    assert out["licence"] == "Apache-2.0"
    assert f"paddleocr=={PINNED_VERSION}" in PRESET_ARGS
    assert out["runs_ocr"] is False
    assert out["bundled"] is False
    assert isinstance(out["installed"], bool)
    assert "paddleocr" not in sys.modules


def test_paddleocr_status_note_honest_dev_only():
    out = paddleocr_status()
    assert "approval" in out["note"]
    assert "not bundled" in out["note"]
    assert "RapidOCR" in out["note"]
