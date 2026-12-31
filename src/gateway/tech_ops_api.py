"""技术组 HTTP 面：日志分析 / API 调试 / 数据库只读查询。

唯一权威 ``src.tech_ops``；Space 成员门（space_guard 单权威，
非成员中性 404）。API 调试执行须写角色，且本面**永不**传
``approved=True``——外发目标（非回环）一律被模块审批门拒绝，
批准后由内部调用方经既有审批系统放行，不在本面自批。
数据库只读查询的库目录按 Space 哈希分目录（与 code_graph 同范式）。
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from typing import Annotated

from pydantic import BaseModel, Field, StrictInt

from ..company_space import SPACE_WRITE_ROLES
from ..tech_ops import api_debug, db_guard, log_analysis
from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from .space_guard import require_space_context

router = APIRouter(prefix="/v1/tech-ops", tags=["tech-ops"])


# debug-check: bounded request shapes (unbounded space/lines/
# url/headers/db/sql and bool max_rows reached the modules).
class LogAnalyzeIn(BaseModel):
    space_id: str = Field(max_length=256)
    lines: List[Annotated[str, Field(max_length=20000)]] = Field(
        default_factory=list, max_length=5000)


class ApiDebugIn(BaseModel):
    space_id: str = Field(max_length=256)
    method: str = Field(default="GET", max_length=16)
    url: str = Field(max_length=8192)
    headers: Dict[str, str] = Field(
        default_factory=dict, max_length=100)
    params: Optional[Dict[str, Any]] = None
    json_body: Optional[Any] = None
    expect: Optional[Dict[str, Any]] = None


class DbQueryIn(BaseModel):
    space_id: str = Field(max_length=256)
    db: str = Field(max_length=256)
    sql: str = Field(max_length=20000)
    max_rows: StrictInt = db_guard.DEFAULT_MAX_ROWS


def _db_base() -> Path:
    env = os.environ.get("JARVIS_TECH_OPS_DB_DIR")
    if env:
        return Path(env)
    from src.common.data_paths import workspace_store_path
    return Path(workspace_store_path("tech-ops.json")).parent / "tech-ops-db"


def _allowlist() -> List[str]:
    raw = os.environ.get("JARVIS_API_DEBUG_ALLOWLIST", "")
    return [h.strip() for h in raw.split(",") if h.strip()]


@router.post("/logs/analyze")
def logs_analyze(body: LogAnalyzeIn,
                 ctx: AccountContext = Depends(
                     require_account_principal)) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id)
    try:
        return log_analysis.analyze(body.space_id, body.lines)
    except log_analysis.LogAnalysisError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/api-debug/execute")
def api_debug_execute(body: ApiDebugIn,
                      ctx: AccountContext = Depends(
                          require_write_account_principal)) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id, SPACE_WRITE_ROLES)
    spec = {"method": body.method, "url": body.url,
            "headers": body.headers, "params": body.params,
            "json": body.json_body}
    try:
        return api_debug.execute(body.space_id, spec, expect=body.expect,
                                 allowlist=_allowlist(), approved=False)
    except api_debug.ApprovalRequired as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except api_debug.ApiDebugError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/db/query")
def db_query(body: DbQueryIn,
             ctx: AccountContext = Depends(
                 require_account_principal)) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id)
    digest = hashlib.sha256(body.space_id.encode()).hexdigest()[:32]
    try:
        out = db_guard.query(digest, body.db, body.sql,
                             base_dir=_db_base(), max_rows=body.max_rows)
    except db_guard.DbGuardError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    out["space_id"] = body.space_id
    return out
