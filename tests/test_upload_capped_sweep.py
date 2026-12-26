import asyncio
import pathlib

import pytest
from fastapi import HTTPException

from src.gateway import calendar_ledger as cl
from src.gateway import multimodal as mm
from src.gateway import ocr as ocr_gw


class FakeUpload:
    def __init__(self, data, filename="x.bin"):
        self._data = data
        self.filename = filename
        self.reads = []

    async def read(self, size=-1):
        self.reads.append(size)
        if size is None or size < 0:
            out, self._data = self._data, b""
            return out
        out, self._data = self._data[:size], self._data[size:]
        return out


def _assert_capped(up, cap):
    assert up.reads and all(0 < s <= cap + 1 for s in up.reads)


def test_ics_import_capped_read():
    cap = 5 * 1024 * 1024
    up = FakeUpload(b"x" * (cap + 100), "a.ics")
    with pytest.raises(HTTPException) as ei:
        asyncio.run(cl.import_ics(file=up, context=None))
    assert ei.value.status_code == 413
    _assert_capped(up, cap)


def test_ledger_image_capped_read():
    cap = 20 * 1024 * 1024
    up = FakeUpload(b"x" * (cap + 100), "r.jpg")
    with pytest.raises(HTTPException) as ei:
        asyncio.run(cl.expense_from_image(file=up, context=None))
    assert ei.value.status_code == 413
    _assert_capped(up, cap)


def test_ocr_recognize_capped_read():
    cap = 20 * 1024 * 1024
    up = FakeUpload(b"x" * (cap + 100), "i.png")
    with pytest.raises(HTTPException) as ei:
        asyncio.run(ocr_gw.ocr_recognize(file=up))
    assert ei.value.status_code == 413
    _assert_capped(up, cap)


def test_multimodal_capped_read():
    cap = 64 * 1024 * 1024
    up = FakeUpload(b"x" * (cap + 100), "v.mp4")
    with pytest.raises(HTTPException) as ei:
        asyncio.run(mm.multimodal_perceive(files=[up], modalities=["video"]))
    assert ei.value.status_code == 400
    _assert_capped(up, cap)


def test_no_uncapped_upload_read_in_gateway_or_api():
    root = pathlib.Path(cl.__file__).resolve().parents[1]
    offenders = []
    for base in (root / "gateway", root / "api"):
        for path in base.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            if "await file.read()" in text or "await upload.read()" in text:
                offenders.append(str(path.relative_to(root)))
    assert offenders == []
