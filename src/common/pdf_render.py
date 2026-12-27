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

判定（缩放转换与 0.5–3.0 范围门含 nan/inf、缩放门先于开
文档、类型/空/20MB/%PDF- 文件头门序、引擎缺失分档、加密
password 子串门与损坏门、页数 0/300 门、页码转换与范围门、
渲染像素 int 截断与 40MP 门、状态形状）唯一权威在 TS 核
sidecar/src/pdf-render-judgement.ts（IPC pdf.render，
global_legacy 信封）；本文件只做探针（pypdfium2/PIL/字节）
与原文回填，探针异常按 TS 选源本地重抛，核心不可用
fail-closed 不编造判定。Space/owner 门在网关层。
"""

from __future__ import annotations

import io
import math
from dataclasses import dataclass
from typing import Any

from src.common.render_value import pdf_verdict_or_none
from src.dual_engine import pdf_render_judgement as _contract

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

# 公开上限名保留给既有调用方/测试；判定上限的唯一权威在
# TS 核心，本模块不以这些值做任何判定。
MAX_PDF_BYTES = 20 * 1024 * 1024
MAX_PAGES = 300
MIN_SCALE = 0.5
MAX_SCALE = 3.0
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


def _judge(method, params):
    """One judgement call to the TS sole authority; fail closed.

    render-check-b: a tampered verdict refilled raw
    (container engine, ``enabled="false"`` status, unknown
    action falling through to a None document). Only the
    TS core's real verdict shape per method refills;
    garbage is a neutral contract refusal."""
    verdict = pdf_verdict_or_none(
        method, params, _contract.judge(method, params))
    if verdict is None:
        raise _contract.PdfRenderContractError(
            "pdf-render core refused: malformed verdict")
    return verdict


def _err(exc):
    return type(exc).__name__ if exc is not None else None


def _float_fact(value, exc):
    if exc is not None:
        return {"error": _err(exc), "kind": None, "value": None}
    if math.isnan(value):
        return {"error": None, "kind": "nan", "value": None}
    if math.isinf(value):
        kind = "inf" if value > 0 else "-inf"
        return {"error": None, "kind": kind, "value": None}
    return {"error": None, "kind": "finite", "value": value}


def _int_fact(value, exc):
    if exc is not None:
        return {"error": _err(exc), "value": None, "value_str": None}
    if value is None:  # not probed: an earlier probe already failed
        return {"error": "NotProbed", "value": None, "value_str": None}
    huge = abs(value) > 9007199254740991
    return {
        "error": None,
        "value": None if huge else value,
        "value_str": str(value) if huge else None,
    }


def _load_engine():
    pdfium = None
    import_exc = None
    try:
        import pypdfium2

        pdfium = pypdfium2
    except Exception as exc:  # probe outcome; TS selects re-raise
        import_exc = exc
    verdict = _judge("load_outcome", {
        "import_error": _err(import_exc),
        "is_import_error": isinstance(import_exc, ImportError),
    })
    if verdict["action"] == "raise":
        raise import_exc
    if verdict["action"] == "raise_unavailable":
        raise PdfRenderUnavailableError(_INSTALL_HINT) from import_exc
    return pdfium


def _open_document(data: bytes):
    is_bytes = False
    isinstance_exc = None
    try:
        is_bytes = isinstance(data, (bytes, bytearray))
    except Exception as exc:  # probe outcome; TS selects re-raise
        isinstance_exc = exc
    nonempty = False
    truthy_exc = None
    if isinstance_exc is None and is_bytes:
        try:
            nonempty = bool(data)
        except Exception as exc:  # probe outcome; TS selects
            truthy_exc = exc
    length = None
    len_exc = None
    if isinstance_exc is None and is_bytes \
            and truthy_exc is None and nonempty:
        try:
            length = len(data)
        except Exception as exc:  # probe outcome; TS selects
            len_exc = exc
    verdict = _judge("open_gate", {
        "isinstance_error": _err(isinstance_exc),
        "is_bytes": is_bytes,
        "truthy_error": _err(truthy_exc),
        "nonempty": nonempty,
        "len_error": _err(len_exc),
        "length": length,
    })
    if verdict["action"] == "raise":
        raise {
            "isinstance": isinstance_exc,
            "truthy": truthy_exc,
            "len": len_exc,
        }[verdict["source"]]
    if verdict["action"] == "raise_empty":
        raise PdfRenderError("PDF 是空的。")
    if verdict["action"] == "raise_too_big":
        raise PdfRenderError(
            f"PDF 太大（{verdict['size_mb']}MB），"
            f"上限 {verdict['max_mb']}MB；请拆分后再上传。")
    has_header = False
    header_exc = None
    try:
        has_header = bytes(data[:1024]).lstrip().startswith(b"%PDF-")
    except Exception as exc:  # probe outcome; TS selects re-raise
        header_exc = exc
    verdict = _judge("header_gate", {
        "header_error": _err(header_exc),
        "has_header": bool(has_header) if header_exc is None else False,
    })
    if verdict["action"] == "raise":
        raise header_exc
    if verdict["action"] == "raise_header":
        raise PdfRenderError("不是有效的 PDF 文件（缺 %PDF- 文件头）。")
    pdfium = _load_engine()
    document = None
    open_exc = None
    try:
        document = pdfium.PdfDocument(bytes(data))
    except Exception as exc:  # probe outcome; TS selects re-raise
        open_exc = exc
    is_unavailable = False
    password_in_message = False
    message_exc = None
    if open_exc is not None:
        is_unavailable = isinstance(open_exc, PdfRenderUnavailableError)
        if not is_unavailable:
            try:
                password_in_message = \
                    "password" in str(open_exc).lower()
            except Exception as exc:  # probe outcome; TS selects
                message_exc = exc
    page_count = None
    doc_len_exc = None
    if open_exc is None:
        try:
            page_count = len(document)
        except Exception as exc:  # probe outcome; TS selects
            doc_len_exc = exc
    verdict = _judge("document_outcome", {
        "open_error": _err(open_exc),
        "is_unavailable": is_unavailable,
        "message_error": _err(message_exc),
        "password_in_message": bool(password_in_message)
        if message_exc is None else False,
        "len_error": _err(doc_len_exc),
        "page_count": page_count,
    })
    if verdict["action"] == "raise":
        raise {"message": message_exc, "len": doc_len_exc}[
            verdict["source"]]
    if verdict["action"] == "raise_unavailable_passthrough":
        raise open_exc
    if verdict["action"] == "raise_encrypted":
        raise PdfRenderError(
            "PDF 已加密，无法渲染；请上传未加密的 PDF 或先解除加密。"
        ) from open_exc
    if verdict["action"] == "raise_corrupt":
        raise PdfRenderError(
            "PDF 文件损坏或格式不合法，无法渲染。") from open_exc
    if verdict["action"] == "raise_no_pages":
        document.close()
        raise PdfRenderError("PDF 没有任何页面。")
    if verdict["action"] == "raise_too_many_pages":
        document.close()
        raise PdfRenderError(
            f"PDF 页数超过上限：{page_count} 页，"
            f"最多 {verdict['max_pages']} 页；"
            "请拆分后再上传。")
    return document, page_count


def pdf_page_info(data: bytes) -> PdfPageInfo:
    """页数与每页尺寸（pt）；不渲染、不提取文本。"""
    document, page_count = _open_document(data)
    try:
        plan = _judge("info_plan", {"page_count": page_count})
        pages = []
        for index in plan["indices"]:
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
    scale_value = None
    scale_exc = None
    try:
        scale_value = float(scale)
    except Exception as exc:  # probe outcome; TS selects re-raise
        scale_exc = exc
    verdict = _judge("scale_gate", {
        "scale": _float_fact(scale_value, scale_exc),
    })
    if verdict["action"] == "raise":
        raise scale_exc
    if verdict["action"] == "raise_scale":
        raise PdfRenderError(
            f"渲染缩放超出范围：{scale}，"
            f"允许 {float(verdict['min_scale'])}–"
            f"{float(verdict['max_scale'])}。")
    document, page_count = _open_document(data)
    try:
        index_value = None
        index_exc = None
        try:
            index_value = int(page_index)
        except Exception as exc:  # probe outcome; TS selects
            index_exc = exc
        verdict = _judge("page_gate", {
            "page_index": _int_fact(index_value, index_exc),
            "page_count": page_count,
        })
        if verdict["action"] == "raise":
            raise index_exc
        if verdict["action"] == "raise_page_range":
            raise PdfRenderError(
                f"页码超出范围：第 {int(page_index) + 1} 页，"
                f"本 PDF 共 {page_count} 页。")
        page = document[int(page_index)]
        try:
            width_pt, height_pt = page.get_size()
            width = None
            width_exc = None
            try:
                width = int(width_pt * float(scale))
            except Exception as exc:  # probe outcome; TS selects
                width_exc = exc
            height = None
            height_exc = None
            if width_exc is None:
                try:
                    height = int(height_pt * float(scale))
                except Exception as exc:  # probe outcome; TS selects
                    height_exc = exc
            verdict = _judge("render_size", {
                "width": _int_fact(width, width_exc),
                "height": _int_fact(height, height_exc),
            })
            if verdict["action"] == "raise":
                raise {"width": width_exc, "height": height_exc}[
                    verdict["source"]]
            if verdict["action"] == "raise_too_many_pixels":
                raise PdfRenderError(
                    f"页面渲染像素太多（{width}x{height}），"
                    f"上限 {verdict['max_mp']}MP，"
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
    version = ""
    import_exc = None
    try:
        import pypdfium2

        version = str(getattr(pypdfium2, "PYPDFIUM_INFO", "") or "")
    except Exception as exc:  # probe outcome; TS selects shape
        import_exc = exc
        version = ""
    version_nonempty = False
    version_bool_exc = None
    if import_exc is None:
        try:
            version_nonempty = bool(version)
        except Exception as exc:  # probe outcome; TS selects
            version_bool_exc = exc
    verdict = _judge("status_shape", {
        "import_error": _err(import_exc),
        "version_nonempty": version_nonempty,
        "version_bool_error": _err(version_bool_exc),
    })
    if verdict["action"] == "raise":
        raise version_bool_exc
    return {
        "engine": verdict["engine"],
        "enabled": verdict["enabled"],
        "version": version if verdict["version_source"] == "version"
        else None,
        "max_pdf_mb": verdict["max_pdf_mb"],
        "max_pages": verdict["max_pages"],
    }
