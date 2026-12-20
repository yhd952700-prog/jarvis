"""be-add2 分片B：zxing-cpp 条码解码 + pypdfium2 PDF 渲染真装入。

* segno 生成 QR -> zxing-cpp 真解码往返（文本+格式，只回这两样）。
* 真 PDF（pypdf writer 造）-> pypdfium2 渲染出 PNG 页图；文本层仍
  pypdf 唯一权威，pdfium 只管渲染，不双写文本提取。
* 限额 fail-closed：大小/类型/像素/页数/缩放；加密/损坏明确报错。
* 生产 API owner+Space 门：主体只认令牌，space_id 服务端验成员。
* 扫描 PDF 知识摄入：渲染页图 -> OCR（引擎在位时），不在位保持
  原 ScannedPdfError 精确文案，绝不空成功。
* 前端设置 ops 行经 observability metrics 单通道消费状态计数。
"""
from __future__ import annotations

import hashlib
import io
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent


def qr_png(text: str) -> bytes:
    import segno

    buf = io.BytesIO()
    segno.make(text, error="m").save(buf, kind="png", scale=8, border=2)
    return buf.getvalue()


def pdf_with_text(pages) -> bytes:
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = PdfWriter()
    for text in pages:
        page = writer.add_blank_page(width=612, height=792)
        font = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })
        font_ref = writer._add_object(font)
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject(
                {NameObject("/F1"): font_ref})})
        content = DecodedStreamObject()
        content.set_data(
            f"BT /F1 24 Tf 72 720 Td ({text}) Tj ET".encode("latin-1"))
        page[NameObject("/Contents")] = writer._add_object(content)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def blank_pdf(page_count: int = 1) -> bytes:
    from pypdf import PdfWriter

    writer = PdfWriter()
    for _ in range(page_count):
        writer.add_blank_page(width=612, height=792)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def encrypted_pdf() -> bytes:
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.encrypt("secret")
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


# ---------------------------------------------------------------- barcode
class TestBarcodeDecode:
    def test_segno_qr_roundtrip_text_and_format_only(self):
        from src.common.barcode_decode import decode_barcodes

        results = decode_barcodes(qr_png("JARVIS-BE-ADD2-B-42"))
        assert len(results) == 1
        assert results[0].text == "JARVIS-BE-ADD2-B-42"
        assert "QR" in results[0].format

    def test_no_barcode_is_empty_list_not_error(self):
        from PIL import Image

        from src.common.barcode_decode import decode_barcodes

        buf = io.BytesIO()
        Image.new("RGB", (200, 200), "white").save(buf, format="PNG")
        assert decode_barcodes(buf.getvalue()) == []

    def test_garbage_and_oversize_fail_closed(self):
        from src.common.barcode_decode import (
            MAX_IMAGE_BYTES,
            BarcodeDecodeError,
            decode_barcodes,
        )

        with pytest.raises(BarcodeDecodeError):
            decode_barcodes(b"not an image at all")
        with pytest.raises(BarcodeDecodeError):
            decode_barcodes(b"")
        with pytest.raises(BarcodeDecodeError):
            decode_barcodes(b"\x89PNG" + b"0" * (MAX_IMAGE_BYTES + 1))

    def test_status_counts_only(self):
        from src.common.barcode_decode import barcode_status

        status = barcode_status()
        assert status["engine"] == "zxing-cpp"
        assert status["enabled"] is True
        assert status["version"]


# ---------------------------------------------------------------- pdf render
class TestPdfRender:
    def test_render_page_to_png(self):
        from PIL import Image

        from src.common.pdf_render import render_pdf_page

        rendered = render_pdf_page(pdf_with_text(["HELLO PDFIUM"]), 0, scale=2.0)
        assert rendered.page_count == 1
        assert rendered.width == 1224
        assert rendered.height == 1584
        with Image.open(io.BytesIO(rendered.png)) as image:
            assert image.format == "PNG"
            assert image.size == (1224, 1584)
            # 页图真有内容（文字像素），不是空白图冒充
            assert image.convert("L").getextrema()[0] < 128

    def test_page_info_and_out_of_range(self):
        from src.common.pdf_render import PdfRenderError, pdf_page_info, render_pdf_page

        info = pdf_page_info(pdf_with_text(["A", "B"]))
        assert info.page_count == 2
        assert info.pages[0].width_pt == 612.0
        with pytest.raises(PdfRenderError):
            render_pdf_page(pdf_with_text(["A"]), 5)

    def test_corrupt_encrypted_oversize_scale_fail_closed(self):
        from src.common.pdf_render import (
            MAX_PDF_BYTES,
            PdfRenderError,
            render_pdf_page,
        )

        with pytest.raises(PdfRenderError):
            render_pdf_page(b"%PDF-1.4 truncated garbage", 0)
        with pytest.raises(PdfRenderError):
            render_pdf_page(encrypted_pdf(), 0)
        with pytest.raises(PdfRenderError):
            render_pdf_page(b"%PDF-" + b"0" * (MAX_PDF_BYTES + 1), 0)
        with pytest.raises(PdfRenderError):
            render_pdf_page(pdf_with_text(["A"]), 0, scale=100.0)
        with pytest.raises(PdfRenderError):
            render_pdf_page(b"", 0)

    def test_status_counts_only(self):
        from src.common.pdf_render import pdf_render_status

        status = pdf_render_status()
        assert status["engine"] == "pypdfium2"
        assert status["enabled"] is True
        assert status["version"]


# ---------------------------------------------------------------- scanned OCR path
class TestScannedPdfOcrPath:
    def test_scanned_pdf_renders_and_ocrs_when_engine_present(self, monkeypatch):
        import src.knowledge.extractors as extractors
        from src.ocr import OcrResult

        seen = {}

        def fake_ocr(data, filename="image.png"):
            seen["png_magic"] = data[:8]
            return OcrResult(text="扫描页识别文字 ALPHA", engine="rapidocr")

        monkeypatch.setattr("src.ocr.ocr_image_bytes", fake_ocr)
        monkeypatch.setattr("src.ocr.ocr_available", lambda: True)
        document = extractors.extract_document(
            blank_pdf(2), "scan.pdf",
            limits=extractors.ExtractionLimits(pdf_page_timeout_seconds=60))
        assert "扫描页识别文字 ALPHA" in document.text
        assert document.page_count == 2
        assert document.metadata["ocr_needs_review"] is True
        assert document.metadata["parser"] == "pypdfium2-render+rapidocr"
        assert seen["png_magic"] == b"\x89PNG\r\n\x1a\n"

    def test_scanned_pdf_without_ocr_keeps_exact_error(self, monkeypatch):
        import src.knowledge.extractors as extractors

        monkeypatch.setattr("src.ocr.ocr_available", lambda: False)
        with pytest.raises(extractors.ScannedPdfError) as raised:
            extractors.extract_document(
                blank_pdf(1), "scan.pdf",
                limits=extractors.ExtractionLimits(
                    pdf_page_timeout_seconds=60))
        assert str(raised.value) == extractors.SCANNED_PDF_MESSAGE


# ---------------------------------------------------------------- gateway API
@pytest.fixture
def media_client(monkeypatch):
    from src.gateway import media_tools
    from src.gateway.policy import require_human_principal

    app = FastAPI()
    app.include_router(
        media_tools.router, dependencies=[])
    app.dependency_overrides[require_human_principal] = lambda: object()
    # owner+Space 门：测试里把账号上下文换成固定主体，space 校验走真函数
    monkeypatch.setattr(
        media_tools, "_account_context",
        lambda request: _FakeContext())
    with TestClient(app) as client:
        yield client


class _FakeNode:
    is_root = True


class _FakeContext:
    principal = "owner-1"
    standalone = True
    subtree = ("owner-1",)
    node = _FakeNode()

    @property
    def is_root(self):
        return True

    @property
    def is_member(self):
        return False


class TestMediaToolsApi:
    def test_barcode_decode_endpoint(self, media_client):
        response = media_client.post(
            "/v1/barcode/decode",
            files={"file": ("qr.png", qr_png("HELLO-BARCODE"), "image/png")})
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["count"] == 1
        assert body["results"][0]["text"] == "HELLO-BARCODE"
        assert "QR" in body["results"][0]["format"]
        assert set(body["results"][0]) == {"text", "format"}

    def test_barcode_decode_rejects_garbage(self, media_client):
        response = media_client.post(
            "/v1/barcode/decode",
            files={"file": ("x.png", b"garbage", "image/png")})
        assert response.status_code == 400

    def test_pdf_render_endpoint_png(self, media_client):
        response = media_client.post(
            "/v1/pdf/render?page=0&scale=1.5",
            files={"file": ("a.pdf", pdf_with_text(["PAGE ONE"]),
                            "application/pdf")})
        assert response.status_code == 200, response.text
        assert response.headers["content-type"].startswith("image/png")
        assert response.content[:8] == b"\x89PNG\r\n\x1a\n"
        assert response.headers["x-pdf-page-count"] == "1"

    def test_pdf_info_endpoint(self, media_client):
        response = media_client.post(
            "/v1/pdf/info",
            files={"file": ("a.pdf", pdf_with_text(["A", "B"]),
                            "application/pdf")})
        assert response.status_code == 200, response.text
        assert response.json()["page_count"] == 2

    def test_space_membership_enforced(self, media_client, monkeypatch):
        # 带不存在/非成员 space_id 必须中性 404，不静默忽略参数
        response = media_client.post(
            "/v1/barcode/decode?space_id=no-such-space",
            files={"file": ("qr.png", qr_png("X"), "image/png")})
        assert response.status_code == 404, response.text


# ---------------------------------------------------------------- frontend
class TestFrontendConsume:
    def test_settings_ops_row_and_single_channel(self):
        island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
            .read_text(encoding="utf-8")
        page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
        # host-modular 后 ops 宿主唯一权威在懒 chunk host-settings.js
        host = (ROOT / "ui2-clean/assets/host-settings.js") \
            .read_text(encoding="utf-8")
        assert "条码与 PDF" in island
        assert "mediaToolsState" in island
        assert page.count('request("/v1/observability/metrics")') == 1
        assert "opsMediaToolsView" in host
        for label in ("条码解码", "PDF 页图渲染", "扫描 PDF"):
            assert label in host, label

    def test_dual_entry_md5_identical(self):
        clean = hashlib.md5(
            (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
        bench = hashlib.md5(
            (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
        assert clean == bench

    def test_metrics_media_tools_block(self, monkeypatch):
        from src.gateway import observability as gateway_observability
        from src.gateway.policy import require_human_principal

        app = FastAPI()
        app.include_router(gateway_observability.router)
        app.dependency_overrides[require_human_principal] = lambda: object()
        with TestClient(app) as client:
            response = client.get("/v1/observability/metrics")
        assert response.status_code == 200, response.text
        media = response.json()["media_tools"]
        assert media["barcode"]["engine"] == "zxing-cpp"
        assert media["barcode"]["enabled"] is True
        assert media["pdf_render"]["engine"] == "pypdfium2"
        assert media["pdf_render"]["enabled"] is True


# ---------------------------------------------------------------- declaration
class TestDeclaration:
    def test_pyproject_and_registry(self):
        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        assert '"zxing-cpp>=' in pyproject
        assert '"pypdfium2>=' in pyproject
        registry = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
        assert "name: zxing-cpp" in registry
        assert "name: pypdfium2" in registry
        notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
        assert "zxing-cpp" in notice
        assert "pypdfium2" in notice
