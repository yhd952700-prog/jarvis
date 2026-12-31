"""Dual-engine 288th batch A: image format
judgement sole authority is the TS core
(media.image_format)."""
import io

import pytest
from PIL import Image

from src.common.image_format import probe_image


def _png(width=3, height=2):
    buf = io.BytesIO()
    Image.new("RGB", (width, height), (10, 20, 30)).save(buf, "PNG")
    return buf.getvalue()


def test_png_probe_fields():
    result = probe_image(_png())
    assert result is not None
    assert result.format == "PNG"
    assert result.media_type == "image/png"
    assert result.extension == "png"
    assert (result.width, result.height) == (3, 2)


def test_allowed_formats_gate_and_case():
    assert probe_image(_png(), allowed_formats={"png"}) is not None
    assert probe_image(_png(), allowed_formats={"JPEG"}) is None
    assert probe_image(_png(), allowed_formats=set()) is None


def test_unknown_allowed_format_raises():
    with pytest.raises(ValueError, match="未知图片格式名"):
        probe_image(_png(), allowed_formats={"PNG", "tiff"})


def test_bad_data_returns_none():
    assert probe_image(b"") is None
    assert probe_image("not-bytes") is None
    assert probe_image(None) is None
    assert probe_image(b"\x89PNG\r\n\x1a\n" + b"\x00" * 64) is None
    assert probe_image(bytearray(_png())) is not None
    assert probe_image(memoryview(_png())) is not None


def test_verify_accepts_real_png():
    assert probe_image(_png(), verify=True) is not None


def test_core_outage_fails_closed(monkeypatch):
    import src.dual_engine.image_format_judgement as contract

    def down():
        raise contract.ImageFormatContractError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.ImageFormatContractError):
        probe_image(_png())
