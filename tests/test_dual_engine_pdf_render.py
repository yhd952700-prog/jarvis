"""pdf_render judgement sole authority is the TS core (168A)."""
from __future__ import annotations

import pytest

from src.common.pdf_render import (
    MAX_PDF_BYTES,
    PdfRenderError,
    pdf_render_status,
    render_pdf_page,
)
from src.dual_engine import pdf_render_judgement as contract


def test_gates_judged_by_ts_core():
    with pytest.raises(PdfRenderError, match="PDF 是空的"):
        render_pdf_page(b"", 0)
    with pytest.raises(PdfRenderError, match="渲染缩放超出范围"):
        render_pdf_page(b"", 0, scale=float("nan"))
    with pytest.raises(PdfRenderError, match="不是有效的 PDF"):
        render_pdf_page(b"not a pdf", 0)
    with pytest.raises(PdfRenderError, match="PDF 太大"):
        render_pdf_page(b"%PDF-" + b"0" * MAX_PDF_BYTES, 0)


def test_status_shape_judged_by_ts_core():
    status = pdf_render_status()
    assert status["engine"] == "pypdfium2"
    assert status["max_pdf_mb"] == 20
    assert status["max_pages"] == 300
    assert isinstance(status["enabled"], bool)


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        render_pdf_page(b"%PDF-1.4 x", 0)
    with pytest.raises(contract.SidecarUnavailableError):
        pdf_render_status()
