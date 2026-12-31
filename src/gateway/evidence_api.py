"""深度研究证据链 HTTP 面（能力建议第1项，P1）。

唯一权威 ``src.ai.evidence_chain``；本模块只适配 HTTP 与权限：
读须 Space 成员（viewer 只读），写（落账本/真研究）须 member+
角色（``SPACE_WRITE_ROLES``）；非成员中立 404 不泄漏存在性
（space_guard 单权威，与 rss_api 同范式）。

契约（与前端 B 对齐）：
- ``GET /v1/evidence?space_id=&task_id=&session_id=`` 最近一轮
  ``{claims:[{claim_id,text,status:supported|conflict|not_found|
  unverified,sources:[{source_id,title,url,publisher,excerpt,
  fetched_at,published_at,trust_tier,stance,kind,file_path,
  file_version,sha256,screenshot_url}]}],conflicts,checked_at,
  not_found_reason}``；无记录明说 not_found，与未接通分开。
- ``GET /v1/evidence/status|runs|runs/{id}`` 计数/列表/单轮
  （跨 Space 与不存在同形 404）。
- ``POST /v1/evidence/runs`` 落一轮结论+证据，状态由守卫裁定。
- ``POST /v1/evidence/research`` 真研究（既有三源+OpenAlex/
  Crossref+深读摘录）落账本；失败诚实降级不编来源。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, StrictBool

from ..ai import evidence_chain as ev
from ..company_space import SPACE_WRITE_ROLES
from .account_context import (AccountContext, require_account_principal,
                              require_write_account_principal)
from .space_guard import require_space_context

router = APIRouter(prefix="/v1/evidence", tags=["evidence-chain"])


def _store_path() -> Optional[Path]:
    return None  # 核心默认账本路径（JARVIS_EVIDENCE_STORE 可覆盖）


class SourceIn(BaseModel):
    title: str = ""
    url: str = ""
    publisher: str = ""
    excerpt: str = ""
    fetched_at: str = ""
    published_at: str = ""
    trust_tier: str = ""
    stance: str = "supports"
    kind: str = "web"
    file_path: str = ""
    file_version: str = ""
    sha256: str = ""
    screenshot_url: str = ""


class ClaimIn(BaseModel):
    text: str
    topic: str = ""
    value: Optional[str] = None
    sources: List[SourceIn] = Field(default_factory=list)
    evidence_urls: List[str] = Field(default_factory=list)


class RunCreate(BaseModel):
    space_id: str
    question: str
    claims: List[ClaimIn] = Field(default_factory=list)
    task_id: str = ""
    session_id: str = ""


class ResearchCreate(BaseModel):
    space_id: str
    question: str
    claims: List[ClaimIn] = Field(default_factory=list)
    task_id: str = ""
    session_id: str = ""
    max_results: int = 6
    include_scholarly: StrictBool = True
    deep_read_top: int = 3


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, path=_store_path(), **kwargs)
    except ev.EvidenceChainError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("")
def latest_evidence(space_id: str = Query(...),
                    task_id: str = Query(default=""),
                    session_id: str = Query(default=""),
                    ctx: AccountContext = Depends(
                        require_account_principal)) -> Dict[str, Any]:
    require_space_context(ctx, space_id)
    return _call(ev.latest_evidence, space_id=space_id, task_id=task_id,
                 session_id=session_id)


@router.get("/status")
def evidence_status(space_id: str = Query(...),
                    ctx: AccountContext = Depends(
                        require_account_principal)) -> Dict[str, Any]:
    require_space_context(ctx, space_id)
    return _call(ev.status, space_id=space_id)


@router.get("/runs")
def list_runs(space_id: str = Query(...),
              task_id: str = Query(default=""),
              session_id: str = Query(default=""),
              limit: int = Query(default=50, ge=0, le=200),
              ctx: AccountContext = Depends(require_account_principal),
              ) -> Dict[str, Any]:
    require_space_context(ctx, space_id)
    rows = _call(ev.list_runs, space_id=space_id, task_id=task_id,
                 session_id=session_id, limit=limit)
    total = _call(ev.count_runs, space_id=space_id, task_id=task_id,
                  session_id=session_id)
    return {"runs": rows, "count": len(rows), "total": total,
            "truncated": len(rows) < total}


@router.get("/runs/{run_id}")
def get_run(run_id: str, space_id: str = Query(...),
            ctx: AccountContext = Depends(require_account_principal),
            ) -> Dict[str, Any]:
    require_space_context(ctx, space_id)
    run = _call(ev.get_run, run_id, space_id=space_id)
    if run is None:
        raise HTTPException(404, detail={
            "code": "evidence_run_not_found", "message": "找不到该证据记录"})
    return run


@router.post("/runs", status_code=201)
def create_run(body: RunCreate,
               ctx: AccountContext = Depends(
                   require_write_account_principal)) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id, SPACE_WRITE_ROLES)
    return _call(ev.record_run, space_id=body.space_id,
                 question=body.question,
                 claims=[c.model_dump() for c in body.claims],
                 task_id=body.task_id, session_id=body.session_id)


@router.post("/research", status_code=201)
def run_research(body: ResearchCreate,
                 ctx: AccountContext = Depends(
                     require_write_account_principal)) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id, SPACE_WRITE_ROLES)
    return _call(ev.research, space_id=body.space_id,
                 question=body.question,
                 claims=[c.model_dump() for c in body.claims] or None,
                 task_id=body.task_id, session_id=body.session_id,
                 max_results=body.max_results,
                 include_scholarly=body.include_scholarly,
                 deep_read_top=body.deep_read_top)
