"""多模态理解 HTTP 面（2026-12-20 多模态深化线）。

* ``GET /v1/multimodal/status`` — 图/屏幕/语音/视频/文各引擎真状态
  （设置状态行唯一口径，``src.ai.perception.multimodal_status``）。
* ``POST /v1/multimodal/perceive`` — 员工多信息结合：一次提交多文件
  （modality 与 files 一一对应）+ 可选文本说明，返回统一观察集与
  结合文本。引擎缺失的源如实标 ENGINE_UNAVAILABLE，不编造。

唯一权威 ``src.ai.perception``；本模块只适配 HTTP。人类主权闸门
与 ocr/voice 同（main.py 注册 dependencies）。本机识别不送上云。
"""

from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from src.ai.perception import multimodal_status, perceive_many
from src.common.perception_value import MAX_NOTE_CHARS, error_text
from src.common.vision_value import filename_or_default, modality_or_none
from src.gateway.engine_blocking import run_engine_blocking

router = APIRouter(prefix="/v1/multimodal", tags=["multimodal"])

_ALLOWED = {"image", "screen", "audio", "video"}
_MAX_FILES = 8
_MAX_FILE_BYTES = 64 * 1024 * 1024


@router.get("/status")
def multimodal_status_endpoint() -> Dict[str, Any]:
    return multimodal_status()


@router.post("/perceive")
async def multimodal_perceive(
    files: List[UploadFile] = File(...),
    modalities: List[str] = Form(...),
    note: str = Form(default=""),
) -> Dict[str, Any]:
    if len(files) != len(modalities):
        raise HTTPException(status_code=400,
                            detail="files 与 modalities 数量须一致")
    if not files or len(files) > _MAX_FILES:
        raise HTTPException(status_code=400,
                            detail=f"一次提交 1-{_MAX_FILES} 个文件")
    # Direct (non-HTTP) callers get the Form default object, not a
    # str; judged text only, garbage reads as no note.
    if not isinstance(note, str):
        note = ""
    if len(note) > MAX_NOTE_CHARS:
        raise HTTPException(status_code=400,
                            detail=f"文本说明上限 {MAX_NOTE_CHARS} 字")
    items: List[Dict[str, Any]] = []
    for upload, modality in zip(files, modalities):
        # Same normalisation as every other perception surface:
        # " IMAGE " is image, garbage echo is bounded.
        clean = modality_or_none(modality)
        if clean not in _ALLOWED:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的模态：{error_text(modality, 64)}")
        data = await upload.read(_MAX_FILE_BYTES + 1)
        if len(data) > _MAX_FILE_BYTES:
            raise HTTPException(status_code=400,
                                detail="单文件上限 64MB")
        items.append({"modality": clean, "data": data,
                      "filename": filename_or_default(
                          upload.filename, "")})
    if note.strip():
        items.append({"modality": "text", "data": note.strip()})
    try:
        return await run_engine_blocking(
            "multimodal_busy", "多模态理解繁忙，稍后再试。",
            perceive_many, items)
    except ValueError as exc:
        raise HTTPException(status_code=400,
                            detail=error_text(str(exc))) from exc
