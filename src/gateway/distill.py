"""提示蒸馏一期机主面（S3-3 DISTILL 线）。

端点（前缀 /v1/distill，鉴权沿示教/例程口径：Owner 人类）：
- GET    /examples            范例列表抽检（可按 category 过滤、分页）
- GET    /examples/{id}       单条范例详情
- DELETE /examples/{id}       按 id 删除（真删：物理删除，不留影子）
- POST   /examples/seed       写入手工种子范例（幂等）
- POST   /examples/harvest    从既有会话记录沉淀（body 给 turns 列表）

S3-4 二期补微调面（同前缀，Owner-only）：
- GET  /finetune/status   通道核实结论 + 流水线状态（如实标付费前一步）
- POST /finetune/export   导出训练集快照（只含公开/内部级、已脱敏）
- POST /finetune/submit   提交训练任务——真通道一律被费用/通道护栏
  拒绝并给人话原因（本期停在付费前一步，不产生任何费用、不虚构任务）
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
    router = APIRouter(prefix="/v1/distill", tags=["distill"], deprecated=True)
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

    @router.get("/finetune/status")
    def finetune_status(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        from src.ai.distill_finetune import CHANNEL_VERIFICATIONS

        return {
            "pipeline_status": "awaiting_paid_channel",
            "note": "流水线已建到付费前一步：没有已核实可用且已配置的真训练通道，本期不产生训练费用、没有已训练的学生模型。",
            "channels": CHANNEL_VERIFICATIONS,
        }

    @router.post("/finetune/export")
    def finetune_export(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        from src.ai.distill_finetune import export_dataset, split_train_heldout

        store = _get_store()
        split = split_train_heldout(store)
        heldout_ids = [ex["example_id"] for ex in split["heldout"]]
        snapshot = export_dataset(store, exclude_ids=heldout_ids)
        snapshot.pop("jsonl", None)
        return {"snapshot": snapshot, "heldout_count": len(heldout_ids)}

    @router.post("/finetune/submit")
    def finetune_submit(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        from src.ai.distill_finetune import (
            DeepSeekChannel,
            FineTuneService,
            export_dataset,
            split_train_heldout,
        )

        store = _get_store()
        split = split_train_heldout(store)
        snapshot = export_dataset(
            store, exclude_ids=[ex["example_id"] for ex in split["heldout"]]
        )
        return FineTuneService().submit_job(
            DeepSeekChannel(), snapshot, base_model="deepseek-v4-flash"
        )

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
