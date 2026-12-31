"""OCR judgement sole authority is TS core (181A)."""
from __future__ import annotations

import io

import pytest
from PIL import Image

from src import ocr
from src.common.engines import EngineUnavailableError
from src.dual_engine import ocr_judgement as contract


def _png(size=(4, 4)):
    buf = io.BytesIO()
    Image.new("RGB", size).save(buf, format="PNG")
    return buf.getvalue()


def test_status_shape_and_gates(monkeypatch):
    monkeypatch.setattr(ocr, "ocr_available", lambda: False)
    status = ocr.ocr_status()
    assert status["available"] is False
    assert status["engine"] is None
    assert "rapidocr-onnxruntime" in status["install_hint"]
    assert "不送上云" in status["note"]
    monkeypatch.setattr(ocr, "ocr_available", lambda: True)
    status = ocr.ocr_status()
    assert status["engine"] == "rapidocr"
    assert status["install_hint"] == ""


def test_check_image_gates(monkeypatch):
    with pytest.raises(ValueError, match="空"):
        ocr._check_image(b"", "a.png")
    with pytest.raises(ValueError, match="不支持的图片格式"):
        ocr._check_image(b"garbage", "a.png")
    monkeypatch.setattr(ocr, "MAX_IMAGE_BYTES", 4)
    with pytest.raises(ValueError, match="太大"):
        ocr._check_image(b"12345", "a.png")
    monkeypatch.setattr(ocr, "MAX_IMAGE_BYTES", 20 * 1024 * 1024)
    monkeypatch.setattr(ocr, "MAX_IMAGE_PIXELS", 10)
    with pytest.raises(ValueError, match="像素太多"):
        ocr._check_image(_png((8, 6)), "a.png")
    monkeypatch.setattr(ocr, "MAX_IMAGE_PIXELS", 40_000_000)
    ocr._check_image(_png(), "a.bin")  # 不抛即过


def test_recognize_engine_absent_and_lines(monkeypatch):
    monkeypatch.setattr(ocr, "ocr_available", lambda: False)
    with pytest.raises(EngineUnavailableError):
        ocr.ocr_image_bytes(_png(), "a.png")

    monkeypatch.setattr(ocr, "ocr_available", lambda: True)
    monkeypatch.setattr(ocr, "_decode_probe", lambda data: object())
    monkeypatch.setattr(
        ocr, "_engine_probe",
        lambda image: [
            ([[0, 0], [10, 5]], " hello ", 0.9),
            ([[1, 1]], "   ", 0.5),
            ([[2, 3], [4, 9]], "world", None),
        ],
    )
    result = ocr.ocr_image_bytes(_png(), "a.png")
    assert result.text == "hello\nworld"
    assert result.engine == "rapidocr"
    assert result.needs_review is True
    assert [(line.text, line.confidence, line.box)
            for line in result.lines] == [
        ("hello", 0.9, (0.0, 0.0, 10.0, 5.0)),
        ("world", 0.0, (2.0, 3.0, 4.0, 9.0)),
    ]
    assert result.privacy["total"] == 0


def test_core_unavailable_fails_closed(monkeypatch):
    def _boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _boom)
    with pytest.raises(RuntimeError):
        ocr.ocr_status()
    with pytest.raises(RuntimeError):
        ocr._check_image(_png(), "a.png")
    with pytest.raises(RuntimeError):
        ocr.ocr_image_bytes(_png(), "a.png")
