"""代码知识图谱 HTTP 面（Graphify，Space 隔离）。

唯一权威 ``src.ai.code_graph``；读须 Space 成员，建图须写角色，
非成员中立 404（space_guard 单权威，与 evidence_api 同范式）。
"""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from ..ai import code_graph as cg
from ..company_space import SPACE_WRITE_ROLES
from .account_context import (AccountContext, require_account_principal,
                              require_write_account_principal)
from .space_guard import require_space_context

router = APIRouter(prefix="/v1/code-graph", tags=["code-graph"])


class BuildIn(BaseModel):
    space_id: str
    root: str


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except cg.CodeGraphError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/status")
def code_graph_status(space_id: str = Query(...),
                      ctx: AccountContext = Depends(
                          require_account_principal)) -> Dict[str, Any]:
    require_space_context(ctx, space_id)
    return _call(cg.status, space_id)


@router.post("/build", status_code=201)
def code_graph_build(body: BuildIn,
                     ctx: AccountContext = Depends(
                         require_write_account_principal)) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id, SPACE_WRITE_ROLES)
    return _call(cg.build, body.space_id, body.root)


@router.get("/explain")
def code_graph_explain(space_id: str = Query(...),
                       concept: str = Query(...),
                       ctx: AccountContext = Depends(
                           require_account_principal)) -> Dict[str, Any]:
    require_space_context(ctx, space_id)
    return _call(cg.explain, space_id, concept)


@router.get("/callers")
def code_graph_callers(space_id: str = Query(...),
                       concept: str = Query(...),
                       ctx: AccountContext = Depends(
                           require_account_principal)) -> Dict[str, Any]:
    require_space_context(ctx, space_id)
    return _call(cg.callers, space_id, concept)
