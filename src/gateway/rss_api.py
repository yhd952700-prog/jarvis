"""RSS/Atom 订阅监测 HTTP 面（能力差距分片B，P1）。

唯一权威 ``src.ai.rss_monitor``；本模块只适配 HTTP 与权限：
读须 Space 成员（owner/root 等效），写（增删改/手动拉取）须
member+ 角色（``SPACE_WRITE_ROLES``）；非成员中性 404 不泄漏
存在性（space_guard 单权威）。SSRF 非法源 422 fail-closed；
拉取失败按核心分档如实返回，不冒充成功。对外发送恒审批，
本面不发送任何对外内容。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, StrictBool, StrictInt

from ..ai import rss_monitor as rss
from ..company_space import SPACE_WRITE_ROLES
from .account_context import (
    AccountContext, require_account_principal,
    require_write_account_principal)
from .space_guard import require_space_context

router = APIRouter(prefix="/v1/rss", tags=["rss-monitor"])


def _store_path() -> Optional[Path]:
    return None  # 核心默认账本路径（JARVIS_RSS_STORE 可覆盖）


class SubscriptionCreate(BaseModel):
    space_id: str
    name: str
    url: str
    interval_seconds: StrictInt = rss.DEFAULT_INTERVAL_SECONDS
    enabled: StrictBool = True


class SubscriptionUpdate(BaseModel):
    space_id: str
    name: Optional[str] = None
    url: Optional[str] = None
    interval_seconds: Optional[StrictInt] = None
    enabled: Optional[StrictBool] = None


class FetchBody(BaseModel):
    space_id: str


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, path=_store_path(), **kwargs)
    except rss.RssError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/status")
def rss_status(space_id: str = Query(...),
               ctx: AccountContext = Depends(require_account_principal),
               ) -> Dict[str, Any]:
    require_space_context(ctx, space_id)
    return _call(rss.status, space_id=space_id)


@router.get("/subscriptions")
def list_subscriptions(
        space_id: str = Query(...),
        ctx: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    require_space_context(ctx, space_id)
    rows = _call(rss.list_subscriptions, space_id=space_id)
    return {"subscriptions": rows, "total": len(rows)}


@router.post("/subscriptions", status_code=201)
def create_subscription(
        body: SubscriptionCreate,
        ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id, SPACE_WRITE_ROLES)
    return _call(rss.add_subscription, space_id=body.space_id,
                 name=body.name, url=body.url,
                 interval_seconds=body.interval_seconds,
                 enabled=body.enabled)


@router.patch("/subscriptions/{sub_id}")
def update_subscription(
        sub_id: str, body: SubscriptionUpdate,
        ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id, SPACE_WRITE_ROLES)
    return _call(rss.update_subscription, sub_id, space_id=body.space_id,
                 name=body.name, url=body.url,
                 interval_seconds=body.interval_seconds,
                 enabled=body.enabled)


@router.delete("/subscriptions/{sub_id}")
def delete_subscription(
        sub_id: str, space_id: str = Query(...),
        ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    require_space_context(ctx, space_id, SPACE_WRITE_ROLES)
    return _call(rss.delete_subscription, sub_id, space_id=space_id)


@router.post("/subscriptions/{sub_id}/fetch")
def fetch_subscription(
        sub_id: str, body: FetchBody,
        ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id, SPACE_WRITE_ROLES)
    return _call(rss.fetch_subscription, sub_id, space_id=body.space_id)


@router.get("/entries")
def list_entries(space_id: str = Query(...),
                 limit: int = Query(default=50, ge=0, le=500),
                 ctx: AccountContext = Depends(require_account_principal),
                 ) -> Dict[str, Any]:
    require_space_context(ctx, space_id)
    rows = _call(rss.list_entries, space_id=space_id, limit=limit)
    total = _call(rss.status, space_id=space_id)["entries"]
    return {"entries": rows, "count": len(rows), "total": total,
            "truncated": len(rows) < total}
