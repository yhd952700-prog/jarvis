"""提示蒸馏一期机主面（S3-3 DISTILL 线）。

端点（前缀 /v1/distill，鉴权沿示教/例程口径：Owner 人类）：
- GET    /examples            范例列表抽检（可按 category 过滤、分页）
- GET    /examples/{id}       单条范例详情
- DELETE /examples/{id}       按 id 删除（真删：物理删除，不留影子）
- POST   /examples/seed       写入手工种子范例（幂等）
- POST   /examples/harvest    从既有会话记录沉淀（body 给 turns 列表）

本面没有任何训练/微调端点：一期零训练成本，真微调与考试门在 S3-4。
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from src.ai.distill import (
    ExampleStore,
    get_example_store,
    harvest_conversation_turns,
    seed_examples,
)

logger = logging.getLogger(__name__)


class HarvestRequest(BaseModel):
    turns: List[Dict[str, Any]] = Field(default_factory=list)
    teacher: str = Field(default="", max_length=200)
    classification: Optional[str] = Field(default=None, max_length=40)
    source_id_prefix: str = Field(default="", max_length=100)


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None,
                 store: Optional[ExampleStore] = None) -> APIRouter:
    from .approvals import _is_root, _no_viewer

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/distill", tags=["distill"])
    _store = store

    def _get_store() -> ExampleStore:
        nonlocal _store
        if _store is None:
            _store = get_example_store()
        return _store

    def _require_root(viewer: Any) -> None:
        if not _is_root(viewer):
            raise HTTPException(
                status_code=403,
                detail={"code": "not_owner", "message": "只有 Owner 能管理蒸馏范例库"},
            )

    @router.get("/examples")
    def list_examples(
        category: Optional[str] = Query(default=None),
        limit: int = Query(default=100, ge=1, le=1000),
        offset: int = Query(default=0, ge=0),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        _require_root(viewer)
        store = _get_store()
        return {
            "examples": store.list_examples(
                category=category, limit=limit, offset=offset
            ),
            "total": store.count(category=category),
        }

    @router.get("/examples/{example_id}")
    def get_example(example_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        example = _get_store().get(example_id)
        if example is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "example_not_found", "message": f"范例不存在：{example_id}"},
            )
        return {"example": example}

    @router.delete("/examples/{example_id}")
    def delete_example(example_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        if not _get_store().delete(example_id):
            raise HTTPException(
                status_code=404,
                detail={"code": "example_not_found", "message": f"范例不存在：{example_id}"},
            )
        return {"deleted": True, "example_id": example_id}

    @router.post("/examples/seed")
    def post_seed(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        return seed_examples(_get_store())

    @router.post("/examples/harvest")
    def post_harvest(payload: HarvestRequest,
                     viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        return harvest_conversation_turns(
            _get_store(),
            payload.turns,
            teacher=payload.teacher,
            classification=payload.classification,
            source_id_prefix=payload.source_id_prefix,
        )

    return router
