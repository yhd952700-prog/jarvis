"""PDF 页图渲染唯一权威（pypdfium2，后端新增第二批分片 B，2026-12-20）。

分工唯一权威、不双写：PDF **文本层提取**仍归 pypdf
（src/knowledge/extractors，BSD-3-Clause）；本模块只管 pypdf
做不了的**页图渲染**（文档预览、扫描 PDF 渲染后 OCR）。pypdfium2
自带文本提取 API 刻意不暴露，避免两套文本权威漂移。PyMuPDF 为
AGPL 登记不装；poppler 系统二进制不随包。

许可证逐件核（实测 5.15.2 wheel 元数据）：pypdfium2 本体
BSD-3-Clause、PDFium Apache-2.0、文档 CC-BY-4.0（不随运行期
分发面）；捆绑原生依赖（freetype/harfbuzz/icu/lcms/libpng/
libjpeg-turbo/openjpeg/zlib 等）均为宽松许可，许可证全文随
wheel 的 dist-info/licenses 分发。wheel 3.8MiB。

fail-closed 限额（进 PDFium 前检查）：文件大小（与知识库上传
20MB 同口径）、页数上限、缩放范围、渲染像素上限防内存炸弹；
加密/损坏明确报错不猜密码。引擎缺失抛 PdfRenderUnavailableError
（调用方映射 503 + 安装提示）。Space/owner 门在网关层。
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from typing import Any

__all__ = [
    "MAX_PAGES",
    "MAX_PDF_BYTES",
    "MAX_RENDER_PIXELS",
    "MAX_SCALE",
    "PdfPageInfo",
    "PdfRenderError",
    "PdfRenderUnavailableError",
    "RenderedPage",
    "pdf_page_info",
    "pdf_render_status",
    "render_pdf_page",
]

#: 与知识库上传上限同口径。
MAX_PDF_BYTES = 20 * 1024 * 1024
#: 页数上限（与 extractors max_pdf_pages 同口径）。
MAX_PAGES = 300
#: 缩放范围：1.0 = 72dpi；3.0 = 216dpi 足够预览/OCR。
MIN_SCALE = 0.5
MAX_SCALE = 3.0
#: 单页渲染像素上限（A3@216dpi 约 25MP 内）。
MAX_RENDER_PIXELS = 40_000_000

_INSTALL_HINT = "PDF 渲染还没装好：先装 pypdfium2（pip install pypdfium2）。"


class PdfRenderError(ValueError):
    """PDF 不合法/加密/超限（调用方映射 400）。"""


class PdfRenderUnavailableError(RuntimeError):
    """pypdfium2 未安装（调用方映射 503 + 安装提示）。"""

    install_hint = _INSTALL_HINT


@dataclass(frozen=True)
class PdfPageSize:
    width_pt: float
    height_pt: float


@dataclass(frozen=True)
class PdfPageInfo:
    page_count: int
    pages: list[PdfPageSize]


@dataclass(frozen=True)
class RenderedPage:
    png: bytes
    width: int
    height: int
    page: int
    page_count: int


def _load_engine():
    try:
        import pypdfium2
    except ImportError as exc:
        raise PdfRenderUnavailableError(_INSTALL_HINT) from exc
    return pypdfium2


def _open_document(data: bytes):
    if not isinstance(data, (bytes, bytearray)) or not data:
        raise PdfRenderError("PDF 是空的。")
    if len(data) > MAX_PDF_BYTES:
        raise PdfRenderError(
            f"PDF 太大（{len(data) // (1024 * 1024)}MB），"
            f"上限 {MAX_PDF_BYTES // (1024 * 1024)}MB；请拆分后再上传。")
    if not bytes(data[:1024]).lstrip().startswith(b"%PDF-"):
        raise PdfRenderError("不是有效的 PDF 文件（缺 %PDF- 文件头）。")
    pdfium = _load_engine()
    try:
        document = pdfium.PdfDocument(bytes(data))
    except PdfRenderUnavailableError:
        raise
    except Exception as exc:
        message = str(exc)
        if "password" in message.lower():
            raise PdfRenderError(
                "PDF 已加密，无法渲染；请上传未加密的 PDF 或先解除加密。"
            ) from exc
        raise PdfRenderError(
            "PDF 文件损坏或格式不合法，无法渲染。") from exc
    page_count = len(document)
    if page_count == 0:
        document.close()
        raise PdfRenderError("PDF 没有任何页面。")
    if page_count > MAX_PAGES:
        document.close()
        raise PdfRenderError(
            f"PDF 页数超过上限：{page_count} 页，最多 {MAX_PAGES} 页；"
            "请拆分后再上传。")
    return document, page_count


def pdf_page_info(data: bytes) -> PdfPageInfo:
    """页数与每页尺寸（pt）；不渲染、不提取文本。"""
    document, page_count = _open_document(data)
    try:
        pages = []
        for index in range(page_count):
            page = document[index]
            try:
                width, height = page.get_size()
            finally:
                page.close()
            pages.append(PdfPageSize(width_pt=float(width),
                                     height_pt=float(height)))
        return PdfPageInfo(page_count=page_count, pages=pages)
    finally:
        document.close()


def render_pdf_page(data: bytes, page_index: int,
                    scale: float = 2.0) -> RenderedPage:
    """渲染指定页（0 基）为 PNG 页图。"""
    if not (MIN_SCALE <= float(scale) <= MAX_SCALE):
        raise PdfRenderError(
            f"渲染缩放超出范围：{scale}，允许 {MIN_SCALE}–{MAX_SCALE}。")
    document, page_count = _open_document(data)
    try:
        if not (0 <= int(page_index) < page_count):
            raise PdfRenderError(
                f"页码超出范围：第 {int(page_index) + 1} 页，"
                f"本 PDF 共 {page_count} 页。")
        page = document[int(page_index)]
        try:
            width_pt, height_pt = page.get_size()
            width = int(width_pt * float(scale))
            height = int(height_pt * float(scale))
            if width * height > MAX_RENDER_PIXELS:
                raise PdfRenderError(
                    f"页面渲染像素太多（{width}x{height}），"
                    f"上限 {MAX_RENDER_PIXELS // 1_000_000}MP，"
                    "请降低缩放。")
            bitmap = page.render(scale=float(scale))
            try:
                image = bitmap.to_pil()
            finally:
                bitmap.close()
        finally:
            page.close()
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return RenderedPage(
            png=buffer.getvalue(), width=image.width, height=image.height,
            page=int(page_index), page_count=page_count)
    finally:
        document.close()


def pdf_render_status() -> dict[str, Any]:
    """计数-only 状态档：渲染引擎是否可用（前端设置 ops 行呈现）。"""
    try:
        import pypdfium2

        version = str(getattr(pypdfium2, "PYPDFIUM_INFO", "") or "")
        enabled = True
    except Exception:
        version = ""
        enabled = False
    return {
        "engine": "pypdfium2",
        "enabled": enabled,
        "version": version or None,
        "max_pdf_mb": MAX_PDF_BYTES // (1024 * 1024),
        "max_pages": MAX_PAGES,
    }
