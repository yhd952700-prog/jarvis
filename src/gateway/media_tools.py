"""条码解码 / PDF 页图渲染 HTTP 面（be-add2 分片 B，2026-12-20）。

* ``POST /v1/barcode/decode`` — 图片上传 -> 条码/二维码文本+格式
  （zxing-cpp 单出口 ``src.common.barcode_decode``）。
* ``POST /v1/pdf/render?page=&scale=`` — PDF 上传 -> 指定页 PNG
  页图（pypdfium2 单出口 ``src.common.pdf_render``；文本层仍归
  pypdf，不双写）。
* ``POST /v1/pdf/info`` — PDF 页数/页尺寸，不渲染。

owner+Space 门：主体只认令牌（require_account_principal），
``?space_id=`` 给定时服务端验 membership（space_guard
effective_space_scope 单权威，非成员中性 404）；不带 space_id
时成员只在 global_legacy 口径、根不限域（Hughes 本地全通）。
文件只在本机处理、不落盘、不外发；大小限额在读入时即截断
（多读 1 字节判超限），类型判定在单出口模块内 fail-closed。
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response

from src.common.barcode_decode import (
    MAX_IMAGE_BYTES,
    BarcodeDecodeError,
    BarcodeUnavailableError,
    decode_barcodes,
)
from src.common.pdf_render import (
    MAX_PDF_BYTES,
    PdfRenderError,
    PdfRenderUnavailableError,
    pdf_page_info,
    render_pdf_page,
)
from src.gateway.engine_blocking import run_engine_blocking

router = APIRouter(prefix="/v1", tags=["media-tools"])


def _account_context(request: Request):
    """令牌 -> 账号上下文（与知识库 _knowledge_scope 同口径）。"""
    from src.gateway.account_context import require_account_principal
    from src.gateway.policy import (
        LEGACY_TOKEN_HEADER,
        STANDARD_TOKEN_HEADER,
        TOKEN_HEADER,
        require_bearer_payload,
    )

    payload = require_bearer_payload(
        x_jarvis_token=request.headers.get(TOKEN_HEADER),
        x_liuhao_token=request.headers.get(LEGACY_TOKEN_HEADER),
        authorization=request.headers.get(STANDARD_TOKEN_HEADER),
    )
    return require_account_principal(payload=payload)


def _gate(request: Request, space_id: str | None) -> str:
    """owner+Space 门：返回经服务端校验的 effective space scope。"""
    context = _account_context(request)
    cleaned = None if space_id is None else str(space_id).strip()
    from src.gateway.space_guard import effective_space_scope

    scope = effective_space_scope(context, cleaned)
    return "" if scope is None else str(scope)


async def _read_capped(file: UploadFile, cap: int, label: str) -> bytes:
    data = await file.read(cap + 1)
    if len(data) > cap:
        raise HTTPException(
            status_code=413,
            detail=f"{label}太大，单文件上限 {cap // (1024 * 1024)}MB。")
    return data


@router.post("/barcode/decode")
async def barcode_decode(
    request: Request,
    file: UploadFile = File(...),
    space_id: str | None = Query(default=None, max_length=128),
) -> dict[str, Any]:
    _gate(request, space_id)
    data = await _read_capped(file, MAX_IMAGE_BYTES, "图片")
    try:
        results = await run_engine_blocking(
            "media_busy", "媒体处理繁忙，稍后再试。",
            decode_barcodes, data)
    except BarcodeUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={"message": str(exc),
                    "install_hint": exc.install_hint}) from exc
    except BarcodeDecodeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "count": len(results),
        "results": [{"text": r.text, "format": r.format} for r in results],
        "engine": "zxing-cpp",
    }


@router.post("/pdf/render")
async def pdf_render(
    request: Request,
    file: UploadFile = File(...),
    page: int = Query(default=0, ge=0, le=10000),
    scale: float = Query(default=2.0, gt=0, le=10),
    space_id: str | None = Query(default=None, max_length=128),
) -> Response:
    _gate(request, space_id)
    data = await _read_capped(file, MAX_PDF_BYTES, "PDF")
    try:
        rendered = await run_engine_blocking(
            "media_busy", "媒体处理繁忙，稍后再试。",
            render_pdf_page, data, page, scale)
    except PdfRenderUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={"message": str(exc),
                    "install_hint": exc.install_hint}) from exc
    except PdfRenderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return Response(
        content=rendered.png,
        media_type="image/png",
        headers={
            "X-Pdf-Page": str(rendered.page),
            "X-Pdf-Page-Count": str(rendered.page_count),
            "X-Pdf-Width": str(rendered.width),
            "X-Pdf-Height": str(rendered.height),
        },
    )


@router.post("/pdf/info")
async def pdf_info(
    request: Request,
    file: UploadFile = File(...),
    space_id: str | None = Query(default=None, max_length=128),
) -> dict[str, Any]:
    _gate(request, space_id)
    data = await _read_capped(file, MAX_PDF_BYTES, "PDF")
    try:
        info = await run_engine_blocking(
            "media_busy", "媒体处理繁忙，稍后再试。",
            pdf_page_info, data)
    except PdfRenderUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={"message": str(exc),
                    "install_hint": exc.install_hint}) from exc
    except PdfRenderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "page_count": info.page_count,
        "pages": [{"width_pt": p.width_pt, "height_pt": p.height_pt}
                  for p in info.pages],
        "engine": "pypdfium2",
    }
