"""企业知识库 / 长期记忆 HTTP 接口。

挂载约定
========

守门线在 ``src/gateway/main.py`` 现有 knowledge 路由之后加两行即可：

.. code-block:: python

    from .knowledge_enterprise import router as knowledge_enterprise_router
    app.include_router(knowledge_enterprise_router)

路由自带走令牌鉴权（``require_viewer``），不需要再套 ``_require_human``。

权限口径
========

* 账号主体只来自经核验的令牌，请求体里的 ``owner`` / ``account`` 字段一律忽略；
* 越权与不存在统一 404，不泄露「存在但不属于你」；
* 文档读按分类可见性（private/team/enterprise）判定，写/删只允许上传者本人；
* 记忆与知识库分库，记忆接口没有任何文档写入口；
* 入库 Space 归属（P1-7）：写端点（分类/文档/记忆新建）省略
  ``space_id`` 时服务端解析——恰一个可见 Space 自动归属、多
  Space 422 ``space_id_required`` 须明示（绝不落 legacy 空桶串
  空间）、无 Space 落 global_legacy；query/body/form 明示
  ``space_id`` 经 membership 校验（非成员中性 404），query 与
  body 冲突 422。查询按 ``space_id`` 精确过滤物理隔离。
"""

from __future__ import annotations

import asyncio
import os
import sqlite3
import tempfile
from pathlib import Path
from typing import Annotated, Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from src.ai.knowledge import memory as memory_service
from src.common.error_detail import safe_error_message
from src.common.query_value import query_offset
from src.ai.knowledge import service
from src.ai.knowledge.service import KnowledgeError, Viewer
from src.ai.knowledge.store import knowledge_files_dir
from src.ai.knowledge.text import TextExtractionError

router = APIRouter(prefix="/v1/knowledge/enterprise", tags=["knowledge-enterprise"])

#: 单文件上限。单机自用场景下 25MB 足够放制度/产品/表格，也不会把请求拖死。
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
_READ_CHUNK = 1024 * 1024


#: 新建写端点（POST）：省略 space_id 时服务端解析归属（P1-7），
#: 不沿用读口径的 legacy/不限域——否则多 Space 同账号文档串空间。
_WRITE_PATH_SUFFIXES = ("/categories", "/documents/upload",
                        "/documents/text", "/memory")


def _resolve_write_space_id(context, explicit: Optional[str]) -> str:
    """写归属解析：明示（含 ``""``=global_legacy）经 membership
    校验；省略时恰一个可见 Space 自动归属、多 Space 422 须明示、
    无 Space 落 global_legacy。解析故障 fail-closed 503。"""
    from src.gateway.space_guard import effective_space_scope, space_principals

    if explicit is not None:
        return effective_space_scope(context, explicit)
    try:
        from src.company_space import get_company_space_store

        spaces = get_company_space_store().list_spaces(
            space_principals(context))
    except Exception as exc:  # noqa: BLE001 - 解析不到绝不落空桶
        raise HTTPException(
            status_code=503,
            detail={"code": "space_resolution_unavailable",
                    "message": "暂时无法确定文档所属 Space，请稍后重试或明示 space_id"},
        ) from exc
    ids = sorted({str(s.get("space_id") or "") for s in spaces} - {""})
    if len(ids) == 1:
        return ids[0]
    if len(ids) > 1:
        raise HTTPException(
            status_code=422,
            detail={"code": "space_id_required",
                    "message": "你属于多个 Space，入库须明示 space_id（query 或请求体）"})
    return ""


def require_viewer(
    request: Request,
    space_id: Optional[str] = Query(default=None, max_length=128),
) -> Viewer:
    """从经核验的令牌推导账号视角；测试可通过依赖覆盖注入。

    ``?space_id=`` 给定时叠加服务端 SpaceContext 校验
    （membership 权威，非成员中性 404）并精确过滤该 Space；
    ``""`` 只看 global_legacy；读省略收敛 space_guard
    effective_space_scope 单权威——成员只看 global_legacy
    （owner/enterprise 可见性不绕成员门），根不限域。
    新建写端点省略则走 ``_resolve_write_space_id`` 归属解析。"""
    from src.gateway.account_context import require_account_principal
    from src.gateway.policy import (
        LEGACY_TOKEN_HEADER,
        STANDARD_TOKEN_HEADER,
        TOKEN_HEADER,
        require_bearer_payload,
    )

    payload = require_bearer_payload(
        x_jarvis_token=request.headers.get(TOKEN_HEADER) or request.headers.get(LEGACY_TOKEN_HEADER),
        authorization=request.headers.get(STANDARD_TOKEN_HEADER),
    )
    context = require_account_principal(payload=payload)
    cleaned = None if space_id is None else str(space_id).strip()
    # body/form space_id 的二次校验与冲突判定需要原始上下文。
    request.state.knowledge_context = context
    request.state.knowledge_space_query = cleaned
    from src.gateway.space_guard import effective_space_scope

    is_write = request.method.upper() == "POST" and \
        request.url.path.rstrip("/").endswith(_WRITE_PATH_SUFFIXES)
    resolved = (_resolve_write_space_id(context, cleaned) if is_write
                else effective_space_scope(context, cleaned))
    return Viewer(
        principal=context.principal,
        subtree=tuple(context.subtree or (context.principal,)),
        is_root=bool(context.is_root),
        space_id=resolved,
    )


def require_write_viewer(
    request: Request,
    space_id: Optional[str] = Query(default=None, max_length=128),
) -> Viewer:
    """Write variant of :func:`require_viewer`: viewer (read-only) 403.

    Same Space resolution as the read dependency; the shared
    ``require_write_principal`` authority runs on the acting token
    first, so a read-only account cannot write knowledge/memory even
    into a Space it may read.
    """
    from src.gateway.policy import (
        LEGACY_TOKEN_HEADER,
        STANDARD_TOKEN_HEADER,
        TOKEN_HEADER,
        require_bearer_payload,
        require_write_principal,
    )

    payload = require_bearer_payload(
        request.headers.get(TOKEN_HEADER),
        request.headers.get(LEGACY_TOKEN_HEADER),
        request.headers.get(STANDARD_TOKEN_HEADER),
    )
    require_write_principal(payload=payload)
    return require_viewer(request, space_id)


def _with_body_space(request: Request, viewer: Viewer,
                     body_space_id: Optional[str]) -> Viewer:
    """请求体/form 明示 space_id：与 query 冲突 422；否则经
    membership 校验后定归属（非成员中性 404）。未明示沿用
    require_viewer 已解析的写归属。"""
    if body_space_id is None:
        return viewer
    cleaned = str(body_space_id).strip()
    query = getattr(request.state, "knowledge_space_query", None)
    if query is not None and query != cleaned:
        raise HTTPException(
            status_code=422,
            detail={"code": "space_id_conflict",
                    "message": "query 与请求体的 space_id 不一致"})
    context = getattr(request.state, "knowledge_context", None)
    if context is None:
        # 依赖覆盖注入（测试）无账号上下文：注入者即权威。
        from dataclasses import replace

        return replace(viewer, space_id=cleaned)
    from dataclasses import replace

    return replace(viewer,
                   space_id=_resolve_write_space_id(context, cleaned))


def _http_error(exc: Exception) -> HTTPException:
    if isinstance(exc, (TextExtractionError, KnowledgeError)):
        return HTTPException(
            status_code=exc.status,
            detail={"code": exc.code, "message": safe_error_message(exc, exc.code)},
        )
    return HTTPException(status_code=500, detail={"code": "internal_error", "message": "服务内部错误"})


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except (KnowledgeError, TextExtractionError) as exc:
        raise _http_error(exc) from exc
    except (sqlite3.OperationalError, OSError) as exc:
        # 存储异常兜底翻译（R3 F-3）：服务层漏翻的满盘/存储错误穿透到
        # 这里时，绝不能落成通用 500「服务内部错误」——磁盘满必须让
        # 用户看到磁盘语义，才知道清理空间而不是反复重试。
        raise _http_error(service.storage_unavailable(exc)) from exc


# ---------------------------------------------------------------------------
# 请求模型
# ---------------------------------------------------------------------------


#: 标签上限与 store.dumps_tags 同口径（knowledge sweep2）：无界标签
#: 会原样落库并在每次列表/检索响应里放大。
_Tag = Annotated[str, Field(max_length=64)]
_Tags = Annotated[List[_Tag], Field(max_length=50)]


class CategoryCreate(BaseModel):
    space_id: Optional[str] = Field(default=None, max_length=128)
    name: str = Field(min_length=1, max_length=80)
    parent_id: str = Field(default="", max_length=128)
    visibility: str = Field(default="team", max_length=32)
    description: str = Field(default="", max_length=2000)


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=80)
    parent_id: Optional[str] = Field(default=None, max_length=128)
    visibility: Optional[str] = Field(default=None, max_length=32)
    description: Optional[str] = Field(default=None, max_length=2000)


class TextIngest(BaseModel):
    space_id: Optional[str] = Field(default=None, max_length=128)
    # 上限对齐 service._MAX_TEXT_CHARS，请求模型先拦不进服务层。
    text: str = Field(min_length=1, max_length=2_000_000)
    title: str = Field(default="", max_length=300)
    category_id: str = Field(default="", max_length=128)
    doc_key: str = Field(default="", max_length=200)
    visibility: str = Field(default="", max_length=32)
    project_id: str = Field(default="", max_length=200)
    source_ref: str = Field(default="", max_length=500)
    description: str = Field(default="", max_length=2000)
    expires_at: Optional[str] = Field(default=None, max_length=64)
    expiry_notice_days: int = Field(default=30, ge=0, le=3650)
    tags: _Tags = Field(default_factory=list)
    note: str = Field(default="", max_length=2000)


class DocumentUpdate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=300)
    category_id: Optional[str] = Field(default=None, max_length=128)
    visibility: Optional[str] = Field(default=None, max_length=32)
    expires_at: Optional[str] = Field(default=None, max_length=64)
    clear_expiry: bool = False
    expiry_notice_days: Optional[int] = Field(default=None, ge=0, le=3650)
    tags: Optional[_Tags] = None
    description: Optional[str] = Field(default=None, max_length=2000)
    project_id: Optional[str] = Field(default=None, max_length=200)
    source_ref: Optional[str] = Field(default=None, max_length=500)


class EnterpriseKnowledgeSearchRequest(BaseModel):
    # query/top_k 上限对齐 /v1/knowledge 孪生面与 service.search 钳制。
    query: str = Field(min_length=1, max_length=8000)
    category_id: str = Field(default="", max_length=128)
    include_subcategories: bool = True
    project_id: str = Field(default="", max_length=200)
    top_k: int = Field(default=8, ge=1, le=50)
    include_expired: bool = False
    min_score: float = Field(default=0.0, ge=-1.0, le=1.0)


class MemoryCreate(BaseModel):
    space_id: Optional[str] = Field(default=None, max_length=128)
    content: str = Field(min_length=1, max_length=20_000)
    title: str = Field(default="", max_length=300)
    project_id: str = Field(default="", max_length=200)
    employee_id: str = Field(default="", max_length=200)
    scope: str = Field(default="personal", max_length=32)
    source: str = Field(default="", max_length=300)
    source_ref: str = Field(default="", max_length=500)
    tags: _Tags = Field(default_factory=list)
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    expires_at: Optional[str] = Field(default=None, max_length=64)


class MemoryUpdate(BaseModel):
    content: Optional[str] = Field(default=None, max_length=20_000)
    title: Optional[str] = Field(default=None, max_length=300)
    project_id: Optional[str] = Field(default=None, max_length=200)
    employee_id: Optional[str] = Field(default=None, max_length=200)
    scope: Optional[str] = Field(default=None, max_length=32)
    source: Optional[str] = Field(default=None, max_length=300)
    source_ref: Optional[str] = Field(default=None, max_length=500)
    tags: Optional[_Tags] = None
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    expires_at: Optional[str] = Field(default=None, max_length=64)
    clear_expiry: bool = False


def _split_tags(raw: str) -> List[str]:
    return [item.strip() for item in raw.replace("，", ",").replace(";", ",").split(",") if item.strip()]


# ---------------------------------------------------------------------------
# 状态与分类
# ---------------------------------------------------------------------------


@router.get("/status")
def knowledge_status(viewer: Viewer = Depends(require_viewer)) -> Dict[str, Any]:
    data = _call(service.status_counts, viewer)
    # 计数-only：不向 viewer 泄服务器 db 绝对路径（前端无此消费者）。
    data["memory_scopes"] = list(memory_service.MEMORY_SCOPES)
    return data


@router.get("/categories")
def get_categories(viewer: Viewer = Depends(require_viewer)) -> Dict[str, Any]:
    tree = _call(service.list_categories, viewer)
    return {"categories": tree}


@router.post("/categories", status_code=201)
def add_category(
    request: Request,
    payload: CategoryCreate, viewer: Viewer = Depends(require_write_viewer)
) -> Dict[str, Any]:
    return _call(
        service.create_category,
        _with_body_space(request, viewer, payload.space_id),
        name=payload.name,
        parent_id=payload.parent_id,
        visibility=payload.visibility,
        description=payload.description,
    )


@router.patch("/categories/{category_id}")
def edit_category(
    category_id: str,
    payload: CategoryUpdate,
    viewer: Viewer = Depends(require_write_viewer),
) -> Dict[str, Any]:
    return _call(
        service.update_category,
        viewer,
        category_id,
        name=payload.name,
        parent_id=payload.parent_id,
        visibility=payload.visibility,
        description=payload.description,
    )


@router.delete("/categories/{category_id}")
def remove_category(
    category_id: str, viewer: Viewer = Depends(require_write_viewer)
) -> Dict[str, Any]:
    return _call(service.delete_category, viewer, category_id)


# ---------------------------------------------------------------------------
# 文档
# ---------------------------------------------------------------------------


@router.post("/documents/upload", status_code=201)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    title: str = Form("", max_length=300),
    category_id: str = Form("", max_length=128),
    doc_key: str = Form("", max_length=200),
    visibility: str = Form("", max_length=32),
    project_id: str = Form("", max_length=200),
    source_ref: str = Form("", max_length=500),
    description: str = Form("", max_length=2000),
    expires_at: str = Form("", max_length=64),
    expiry_notice_days: int = Form(30, ge=0, le=3650),
    tags: str = Form("", max_length=4000),
    note: str = Form("", max_length=2000),
    allow_low_quality: bool = Form(False),
    space_id: Optional[str] = Form(None, max_length=128),
    viewer: Viewer = Depends(require_write_viewer),
) -> Dict[str, Any]:
    filename = (file.filename or "").strip()
    if not filename:
        raise HTTPException(
            status_code=422, detail={"code": "invalid_request", "message": "请选择要上传的文件"}
        )
    # 落盘与 ingest（提取/嵌入/落库）都是同步阻塞：走 files 共享
    # 有界池（v38），慢盘/慢嵌入不堵网关事件循环；池满 503
    # retryable。取消时工作线程跑完恰一次，不重复入库。
    from .files import _run_file_blocking

    def _create():
        incoming = knowledge_files_dir() / "_incoming"
        incoming.mkdir(parents=True, exist_ok=True)
        handle, temp_name = tempfile.mkstemp(
            prefix="upload_", dir=incoming)
        return Path(temp_name), os.fdopen(handle, "wb")

    temp_path, sink = await _run_file_blocking(_create)
    written = 0
    pending = None

    def _discard(_task=None):
        try:
            sink.close()
        except OSError:
            pass
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:  # pragma: no cover - 清理失败不影响业务结果
                pass

    try:
        while True:
            block = await file.read(_READ_CHUNK)
            if not block:
                break
            written += len(block)
            if written > MAX_UPLOAD_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail={
                        "code": "file_too_large",
                        "message": f"文件超过 {MAX_UPLOAD_BYTES // (1024 * 1024)}MB 上限",
                    },
                )
            pending = asyncio.ensure_future(_run_file_blocking(
                lambda block=block: sink.write(block)))
            await asyncio.shield(pending)
            pending = None
        pending = asyncio.ensure_future(
            _run_file_blocking(sink.close))
        await asyncio.shield(pending)
        pending = None
        await file.close()
        pending = asyncio.ensure_future(_run_file_blocking(
            lambda: _call(
                service.ingest_file,
                _with_body_space(request, viewer, space_id),
                source=temp_path,
                filename=filename,
                title=title,
                category_id=category_id,
                doc_key=doc_key,
                visibility=visibility,
                project_id=project_id,
                source_ref=source_ref,
                description=description,
                expires_at=expires_at or None,
                expiry_notice_days=expiry_notice_days,
                tags=_split_tags(tags) if tags.strip() else [],
                note=note,
                allow_low_quality=allow_low_quality,
            )))
        result = await asyncio.shield(pending)
        pending = None
        _discard()
        return result
    except asyncio.CancelledError:
        # 写/ingest 线程仍在跑时不能删源文件与之竞态：等它真
        # 结束再清理，ingest 恰一次完成，取消语义不变。
        if pending is not None and not pending.done():
            pending.add_done_callback(_discard)
        else:
            _discard()
        raise
    except BaseException:
        _discard()
        raise


@router.post("/documents/text", status_code=201)
def ingest_text(
    request: Request,
    payload: TextIngest, viewer: Viewer = Depends(require_write_viewer)
) -> Dict[str, Any]:
    return _call(
        service.ingest_text,
        _with_body_space(request, viewer, payload.space_id),
        text=payload.text,
        title=payload.title,
        category_id=payload.category_id,
        doc_key=payload.doc_key,
        visibility=payload.visibility,
        project_id=payload.project_id,
        source_ref=payload.source_ref,
        description=payload.description,
        expires_at=payload.expires_at,
        expiry_notice_days=payload.expiry_notice_days,
        tags=payload.tags,
        note=payload.note,
    )


@router.get("/documents")
def get_documents(
    category_id: str = Query(""),
    include_subcategories: bool = Query(True),
    project_id: str = Query(""),
    include_expired: bool = Query(False),
    q: str = Query("", max_length=2000),
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
    viewer: Viewer = Depends(require_viewer),
) -> Dict[str, Any]:
    return _call(
        service.list_documents,
        viewer,
        category_id=category_id,
        include_subcategories=include_subcategories,
        project_id=project_id,
        include_expired=include_expired,
        q=q,
        limit=limit,
        offset=query_offset(offset),
    )


@router.get("/documents/{document_id}")
def get_document(
    document_id: str,
    include_text: bool = Query(True),
    viewer: Viewer = Depends(require_viewer),
) -> Dict[str, Any]:
    return _call(service.get_document, viewer, document_id, include_text=include_text)


@router.patch("/documents/{document_id}")
def patch_document(
    document_id: str,
    payload: DocumentUpdate,
    viewer: Viewer = Depends(require_write_viewer),
) -> Dict[str, Any]:
    return _call(
        service.update_document,
        viewer,
        document_id,
        title=payload.title,
        category_id=payload.category_id,
        visibility=payload.visibility,
        expires_at=payload.expires_at,
        clear_expiry=payload.clear_expiry,
        expiry_notice_days=payload.expiry_notice_days,
        tags=payload.tags,
        description=payload.description,
        project_id=payload.project_id,
        source_ref=payload.source_ref,
    )


@router.delete("/documents/{document_id}")
def remove_document(
    document_id: str, viewer: Viewer = Depends(require_write_viewer)
) -> Dict[str, Any]:
    return _call(service.delete_document, viewer, document_id)


@router.get("/documents/{document_id}/versions/{version}")
def get_document_version(
    document_id: str,
    version: int,
    viewer: Viewer = Depends(require_viewer),
) -> Dict[str, Any]:
    return _call(service.get_version, viewer, document_id, version)


@router.get("/documents/{document_id}/diff")
def diff_document_versions(
    document_id: str,
    from_version: int = Query(..., ge=1),
    to_version: int = Query(..., ge=1),
    viewer: Viewer = Depends(require_viewer),
) -> Dict[str, Any]:
    return _call(service.diff_versions, viewer, document_id, from_version, to_version)


@router.get("/documents/{document_id}/file")
def download_document(
    document_id: str,
    version: Optional[int] = Query(None, ge=1),
    viewer: Viewer = Depends(require_viewer),
):
    path, filename, mime = _call(service.document_file_info, viewer, document_id, version)
    return FileResponse(path=str(path), filename=filename, media_type=mime)


@router.post("/search")
def search_documents(
    payload: EnterpriseKnowledgeSearchRequest, viewer: Viewer = Depends(require_viewer)
) -> Dict[str, Any]:
    return _call(
        service.search,
        viewer,
        payload.query,
        category_id=payload.category_id,
        include_subcategories=payload.include_subcategories,
        project_id=payload.project_id,
        top_k=payload.top_k,
        include_expired=payload.include_expired,
        min_score=payload.min_score,
    )


@router.get("/expiring")
def get_expiring(
    days: int = Query(30, ge=0, le=3650),
    limit: int = Query(100, ge=1, le=200),
    viewer: Viewer = Depends(require_viewer),
) -> Dict[str, Any]:
    return _call(service.expiring_documents, viewer, days=days, limit=limit)


# ---------------------------------------------------------------------------
# 长期记忆（独立库）
# ---------------------------------------------------------------------------


@router.get("/memory")
def get_memories(
    project_id: str = Query(""),
    employee_id: str = Query(""),
    scope: str = Query(""),
    q: str = Query("", max_length=2000),
    include_expired: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    viewer: Viewer = Depends(require_viewer),
) -> Dict[str, Any]:
    return _call(
        memory_service.list_memories,
        viewer,
        project_id=project_id,
        employee_id=employee_id,
        scope=scope,
        q=q,
        include_expired=include_expired,
        limit=limit,
        offset=query_offset(offset),
    )


@router.post("/memory", status_code=201)
def add_memory(
    request: Request,
    payload: MemoryCreate, viewer: Viewer = Depends(require_write_viewer)
) -> Dict[str, Any]:
    return _call(
        memory_service.create_memory,
        _with_body_space(request, viewer, payload.space_id),
        content=payload.content,
        title=payload.title,
        project_id=payload.project_id,
        employee_id=payload.employee_id,
        scope=payload.scope,
        source=payload.source,
        source_ref=payload.source_ref,
        tags=payload.tags,
        confidence=payload.confidence,
        expires_at=payload.expires_at,
    )


@router.get("/memory/views")
def get_memory_views(viewer: Viewer = Depends(require_viewer)) -> Dict[str, Any]:
    return _call(memory_service.memory_views, viewer)


@router.get("/memory/{memory_id}")
def get_memory(memory_id: str, viewer: Viewer = Depends(require_viewer)) -> Dict[str, Any]:
    return _call(memory_service.get_memory, viewer, memory_id)


@router.patch("/memory/{memory_id}")
def patch_memory(
    memory_id: str,
    payload: MemoryUpdate,
    viewer: Viewer = Depends(require_write_viewer),
) -> Dict[str, Any]:
    return _call(
        memory_service.update_memory,
        viewer,
        memory_id,
        content=payload.content,
        title=payload.title,
        project_id=payload.project_id,
        employee_id=payload.employee_id,
        scope=payload.scope,
        source=payload.source,
        source_ref=payload.source_ref,
        tags=payload.tags,
        confidence=payload.confidence,
        expires_at=payload.expires_at,
        clear_expiry=payload.clear_expiry,
    )


@router.delete("/memory/{memory_id}")
def remove_memory(
    memory_id: str, viewer: Viewer = Depends(require_write_viewer)
) -> Dict[str, Any]:
    return _call(memory_service.delete_memory, viewer, memory_id)


__all__ = ["router", "require_viewer", "MAX_UPLOAD_BYTES"]
