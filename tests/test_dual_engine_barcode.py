"""barcode judgement sole authority is the TS core (170A)."""
from __future__ import annotations

import pytest

from src.common.barcode_decode import (
    BarcodeDecodeError,
    BarcodeUnavailableError,
    barcode_status,
    decode_barcodes,
)
from src.dual_engine import barcode_judgement as contract


def _png(width=200, height=200):
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (width, height), "white").save(buf, format="PNG")
    return buf.getvalue()


def test_gates_judged_by_ts_core():
    # Engine may be absent in this venv; gate order is
    # proven either way (empty list or unavailable).
    try:
        assert decode_barcodes(_png()) == []
    except BarcodeUnavailableError:
        assert barcode_status()["enabled"] is False
    with pytest.raises(BarcodeDecodeError, match="图片是空的"):
        decode_barcodes(b"")
    with pytest.raises(BarcodeDecodeError, match="图片是空的"):
        decode_barcodes("not bytes")  # type: ignore[arg-type]
    with pytest.raises(BarcodeDecodeError, match="不支持的图片格式"):
        decode_barcodes(b"not an image at all")
    with pytest.raises(BarcodeDecodeError, match="图片太大（11MB）"):
        decode_barcodes(b"\x89PNG" + b"0" * (11 * 1024 * 1024))
    status = barcode_status()
    assert status["engine"] == "zxing-cpp"
    assert status["max_image_mb"] == 10
    assert status["enabled"] is (status["version"] is not None)


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        decode_barcodes(_png())
    with pytest.raises(contract.SidecarUnavailableError):
        barcode_status()
