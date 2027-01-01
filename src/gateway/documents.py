"""文档生成 HTTP 面（2026-12-19 后端建议 D 分片 A）。

* ``POST /v1/documents/pdf``  — 标题/段落/表格 -> PDF 下载
* ``POST /v1/documents/xlsx`` — 工作表（公式单元格）-> XLSX 下载
* ``POST /v1/documents/pptx`` — 标题/幻灯片 -> PPTX 下载

生成核心单出口 ``src.documents.generate``（reportlab/openpyxl/
python-pptx 成熟核心）。写操作走 ``require_write_account_principal``；
带 ``space_id`` 必须服务端验 membership（与语音面同口径，非成员
中性 404、绝不静默降全局）。挂载时由 ``main.py`` 加人类主权闸门。
引擎缺失 503 + 人话，输入非法 400 人话，不编文件。
"""

from __future__ import annotations

import logging
import re
from typing import Annotated, Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field, field_validator

from src.common.engines import EngineUnavailableError
from src.documents.generate import generate_pdf, generate_pptx, generate_xlsx

from .account_context import AccountContext, require_write_account_principal
from .engine_blocking import run_engine_blocking
from .space_guard import require_space_context

router = APIRouter(prefix="/v1/documents", tags=["documents"])

logger = logging.getLogger(__name__)


def _validated_space_id(context: AccountContext, space_id: str) -> str:
    # 容器 space 绝不 repr 成 id、更绝不静默降全局绕隔离。
    if space_id is not None and type(space_id) is not str:
        raise ValueError("space_id 必须是文本")
    space = (space_id or "").strip()
    if len(space) > 200 or any(ch.isspace() for ch in space):
        raise ValueError("space_id 不合法")
    if not space or space == "global":
        return ""
    require_space_context(context, space)
    return space


def _space_or_400(context: AccountContext, space_id: str) -> str:
    """Malformed space_id is a client error, never a 500."""
    try:
        return _validated_space_id(context, space_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _filename(title: str, ext: str) -> str:
    from src.common.filename_value import cap_filename
    from src.common.sanitize_value import windows_reserved

    if type(ext) is not str or not re.fullmatch(r"[a-z0-9]{1,10}", ext):
        raise ValueError("文档扩展名不合法")
    base = re.sub(
        r"[^A-Za-z0-9._-]+", "-",
        title if type(title) is str else "").strip("-.")
    base = cap_filename(base or "document", 180)
    if windows_reserved(base):
        base = "_" + base
    return f"{base}.{ext}"


class PdfRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    paragraphs: List[Annotated[str, Field(max_length=5000)]] = Field(
        default_factory=list, max_length=200)
    table: List[Annotated[
        List[Annotated[str, Field(max_length=5000)]],
        Field(max_length=32)]] = Field(
        default_factory=list, max_length=500)
    space_id: str = Field(default="", max_length=200)


class XlsxRequest(BaseModel):
    title: str = Field(default="workbook", max_length=200)
    sheets: List[Dict[str, Any]] = Field(..., min_length=1, max_length=20)
    space_id: str = Field(default="", max_length=200)

    @field_validator("sheets")
    @classmethod
    def _inner_bounds(cls, sheets):
        # Inner shapes were unbounded: 200k rows / 500k-char
        # cells rode into extraction before the TS gate
        # (document-check d). Bound only real list/str shapes;
        # garbage shapes stay for generate judgement (400).
        for sheet in sheets:
            rows = sheet.get("rows") if type(sheet) is dict else None
            if type(rows) is not list:
                continue
            if len(rows) > 5000:
                raise ValueError("工作表行数太多（上限 5000 行）。")
            for row in rows:
                if type(row) is not list:
                    continue
                if len(row) > 64:
                    raise ValueError("工作表列数太多（上限 64 列）。")
                for cell in row:
                    if type(cell) is str and len(cell) > 5000:
                        raise ValueError("单元格太长（上限 5000 字）。")
        return sheets


class PptxRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    slides: List[Dict[str, Any]] = Field(default_factory=list, max_length=100)
    space_id: str = Field(default="", max_length=200)

    @field_validator("slides")
    @classmethod
    def _inner_bounds(cls, slides):
        for slide in slides:
            bullets = slide.get("bullets") \
                if type(slide) is dict else None
            if type(bullets) is not list:
                continue
            if len(bullets) > 50:
                raise ValueError("单页要点太多（上限 50 条）。")
            for bullet in bullets:
                if type(bullet) is str and len(bullet) > 5000:
                    raise ValueError("单条要点太长（上限 5000 字）。")
        return slides


async def _generate(func, *args) -> bytes:
    try:
        return await run_engine_blocking(
            "documents_busy", "文档生成繁忙，稍后再试。", func, *args)
    except EngineUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={"message": exc.detail, "install_hint": exc.install_hint},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except TypeError as exc:
        # Judged-shape extraction replays TypeError for container
        # titles/cells; that is bad input, not a server crash.
        # Neutral copy: internal detail never rides out.
        raise HTTPException(
            status_code=400, detail="文档输入不合法。") from exc


def _download(data: bytes, filename: str, media_type: str) -> Response:
    from src.common.filename_value import disposition_attachment

    return Response(
        content=data,
        media_type=media_type,
        headers={"Content-Disposition": disposition_attachment(filename)},
    )


@router.post("/pdf")
async def documents_pdf(
    body: PdfRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Response:
    _space_or_400(context, body.space_id)
    data = await _generate(
        generate_pdf, body.title, body.paragraphs, body.table or None
    )
    return _download(data, _filename(body.title, "pdf"), "application/pdf")


@router.post("/xlsx")
async def documents_xlsx(
    body: XlsxRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Response:
    _space_or_400(context, body.space_id)
    data = await _generate(generate_xlsx, body.sheets)
    return _download(
        data,
        _filename(body.title, "xlsx"),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@router.post("/pptx")
async def documents_pptx(
    body: PptxRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Response:
    _space_or_400(context, body.space_id)
    data = await _generate(generate_pptx, body.title, body.slides)
    return _download(
        data,
        _filename(body.title, "pptx"),
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )
