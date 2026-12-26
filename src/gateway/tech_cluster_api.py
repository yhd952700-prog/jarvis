"""技术簇 HTTP 面（2026-12-23）：技术20 七薄切片的网关入口。

功能开关 / 时区货币 / 断点续传账本 / 协作冲突 / 边缘就绪 /
容量预算 / 灰度门。存量权威不重造：tech_ops_api 仍管日志分析 /
API 调试 / DB 只读，tus 传输与落盘仍归 gateway/tus_uploads
（/v1/files/tus）——本面续传只暴露判定账本，committed_to_disk
恒 False，不作第二落盘权威；通道选择仍归 upgrade/channels，
灰度判定只产建议，bypasses_release_gate 恒 False，请求绕过
正式包门一律拒绝。

Space 隔离 fail-closed：每端点必带 space_id，服务端验成员
（space_guard.require_space_context 单权威，非成员中性 404）；
写端点另须写角色；功能开关 define 变更须 Space owner 角色
（Owner 专属口径），evaluate 只读且 approval_required 透传，
开关绝不绕审批。flag 注册表为进程内判定层，持久化未接线
如实登记 overview.not_exposed，重启即清不冒充已存。
挂载时由 main.py 加人类主权闸门。
"""
from __future__ import annotations

import binascii
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..common import (
    canary_gate,
    capacity_budget,
    collab_edit,
    edge_readiness,
    money_time,
)
from ..common.feature_flags import FlagRegistry
from ..common.resumable_upload import UploadLedger
from ..company_space import ROLE_OWNER, SPACE_WRITE_ROLES
from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from .space_guard import require_space_context
from src.common.base64_codec import b64_decode

router = APIRouter(prefix="/v1/tech-cluster", tags=["tech-cluster"])

# 进程内判定层单例（持久化未接线，见 overview.not_exposed）
_flags = FlagRegistry()
_uploads = UploadLedger()

# 技术20 存量保留 13 项：唯一权威登记，不在本面重造入口
RETAINED = [
    {"key": "performance_tuning", "authority": "performance/cache+CI预算门"},
    {"key": "dr_drill", "authority": "backup restic+age+dr_readiness"},
    {"key": "offline_sync", "authority": "sync pycrdt CRDT"},
    {"key": "plugin_sandbox", "authority": "plugins/sandbox"},
    {"key": "tracing", "authority": "observability/tracing OTel"},
    {"key": "chaos_test", "authority": "reliability/chaos_drill"},
    {"key": "data_migration", "authority": "Alembic+upgrade/migration_registry"},
    {"key": "message_queue", "authority": "kernels/event msg_bus+outbox"},
    {"key": "fulltext_search", "authority": "common/fulltext_search tantivy+FTS5"},
    {"key": "vector_search", "authority": "knowledge/vector_store+local_embedding"},
    {"key": "checkpoint_resume", "authority": "tasks/checkpoint+journal水位"},
    {"key": "hot_update", "authority": "upgrade signed updater+channels"},
    {"key": "i18n", "authority": "英文词典，第二语言 i18next 触发"},
    {"key": "tus_transport", "authority": "gateway/tus_uploads /v1/files/tus"},
    {"key": "tech_ops", "authority": "gateway/tech_ops_api 日志/调试/DB只读"},
]
NOT_EXPOSED = [
    "flag_persistence_restart_clears",
    "yjs_runtime_poc_pending",
    "llama_cpp_runtime_poc_pending",
    "fx_live_rate_source_needs_hughes_approval",
    "upload_commit_to_disk_via_tus_only",
]


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _read_gate(ctx: AccountContext, space_id: str) -> str:
    require_space_context(ctx, space_id)
    return space_id


def _write_gate(ctx: AccountContext, space_id: str) -> str:
    require_space_context(ctx, space_id, SPACE_WRITE_ROLES)
    return space_id


class SpaceIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)


# ---------------------------------------------------------------- 总览

@router.get("/overview")
def overview(space_id: str = Query(min_length=1, max_length=128),
             ctx: AccountContext = Depends(require_account_principal)):
    space = _read_gate(ctx, space_id)
    return {
        "space_id": space,
        "wired": ["feature_flags", "money_time", "resumable_upload_ledger",
                  "collab_edit", "edge_readiness", "capacity_budget",
                  "canary_gate"],
        "retained": RETAINED,
        "not_exposed": NOT_EXPOSED,
        "bypasses_release_gate": False,
        "committed_to_disk": False,
        "egress": False,
    }


# ------------------------------------------------------------ 功能开关

class FlagDefineIn(SpaceIn):
    key: str = Field(min_length=1, max_length=128)
    spaces: List[str] = Field(default_factory=list, max_length=100)
    allowlist: List[str] = Field(default_factory=list, max_length=1000)
    percentage: int = Field(default=0, ge=0, le=100)
    approval_required: bool = False


class FlagEvaluateIn(SpaceIn):
    key: str = Field(min_length=1, max_length=128)
    subject: str = Field(default="", max_length=200)


@router.post("/feature-flags/define")
def flag_define(body: FlagDefineIn,
                ctx: AccountContext = Depends(
                    require_write_account_principal)):
    # 开关变更 Owner 专属：须本 Space owner 角色，非 owner 成员 403，
    # 非成员中性 404（space_guard 单权威区分）。
    require_space_context(ctx, body.space_id, (ROLE_OWNER,))
    _call(_flags.define, body.key, spaces=set(body.spaces),
          allowlist=set(body.allowlist), percentage=body.percentage,
          approval_required=body.approval_required)
    return {"defined": True, "key": body.key,
            "approval_required": body.approval_required,
            "persisted": False}


@router.post("/feature-flags/evaluate")
def flag_evaluate(body: FlagEvaluateIn,
                  ctx: AccountContext = Depends(
                      require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    subject = body.subject or ctx.principal
    out = _flags.evaluate(body.key, space_id=space, subject=subject)
    out["key"] = body.key
    return out


# ------------------------------------------------------------ 时区货币

class MoneyTimeIn(SpaceIn):
    timestamp_utc: str = Field(min_length=1, max_length=64)
    zone: str = Field(min_length=1, max_length=64)
    minor: int
    currency: str = Field(min_length=3, max_length=3)
    to_currency: Optional[str] = Field(default=None, max_length=3)
    fx_snapshot: Optional[Dict[str, Any]] = None
    now_utc: Optional[str] = Field(default=None, max_length=64)
    max_age_seconds: int = Field(default=3600, ge=0, le=86400 * 30)


@router.post("/money-time/convert")
def money_time_convert(body: MoneyTimeIn,
                       ctx: AccountContext = Depends(
                           require_account_principal)):
    _read_gate(ctx, body.space_id)
    dt = _call(money_time.parse_utc, body.timestamp_utc)
    money = _call(money_time.Money, body.minor, body.currency)
    out: Dict[str, Any] = {
        "utc": dt.isoformat(),
        "local": _call(money_time.format_in_zone, dt, body.zone),
        "money": money.format(),
        "minor": money.minor, "currency": money.currency,
        "converted": None,
    }
    if body.to_currency:
        if not body.fx_snapshot or not body.now_utc:
            raise HTTPException(
                status_code=422,
                detail="fx snapshot with source and now_utc required")
        conv = _call(money_time.convert_money, money, body.to_currency,
                     body.fx_snapshot, now_utc=body.now_utc,
                     max_age_seconds=body.max_age_seconds)
        out["converted"] = {"minor": conv.minor,
                            "currency": conv.currency,
                            "formatted": conv.format()}
    return out


# -------------------------------------------------------- 断点续传账本

class UploadCreateIn(SpaceIn):
    total_bytes: int = Field(ge=0)
    filename: str = Field(min_length=1, max_length=255)


class UploadAppendIn(SpaceIn):
    offset: int = Field(ge=0)
    chunk_base64: str = Field(default="", max_length=1_400_000)


def _upload_out(extra: Dict[str, Any]) -> Dict[str, Any]:
    return {**extra, "committed_to_disk": False,
            "transport_authority": "/v1/files/tus"}


@router.post("/uploads/ledger", status_code=201)
def upload_create(body: UploadCreateIn,
                  ctx: AccountContext = Depends(
                      require_write_account_principal)):
    space = _write_gate(ctx, body.space_id)
    sid = _call(_uploads.create, space_id=space,
                total_bytes=body.total_bytes, filename=body.filename)
    return _upload_out({"upload_id": sid, "offset": 0,
                        "total_bytes": body.total_bytes})


@router.post("/uploads/ledger/{upload_id}/append")
def upload_append(upload_id: str, body: UploadAppendIn,
                  ctx: AccountContext = Depends(
                      require_write_account_principal)):
    space = _write_gate(ctx, body.space_id)
    try:
        chunk = b64_decode(body.chunk_base64)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(status_code=422,
                            detail="chunk_base64 invalid") from exc
    offset = _call(_uploads.append, upload_id, space_id=space,
                   offset=body.offset, chunk=chunk)
    return _upload_out({"upload_id": upload_id, "offset": offset})


@router.post("/uploads/ledger/{upload_id}/complete")
def upload_complete(upload_id: str, body: SpaceIn,
                    ctx: AccountContext = Depends(
                        require_write_account_principal)):
    space = _write_gate(ctx, body.space_id)
    return _upload_out(_call(_uploads.complete, upload_id, space_id=space))


# ------------------------------------------------------------ 协作冲突

class CollabIn(SpaceIn):
    vector_a: Dict[str, int] = Field(default_factory=dict)
    vector_b: Dict[str, int] = Field(default_factory=dict)
    peers: List[Dict[str, Any]] = Field(default_factory=list, max_length=500)
    now: float = 0
    ttl_seconds: float = Field(default=60, ge=0, le=86400)


@router.post("/collab/check")
def collab_check(body: CollabIn,
                 ctx: AccountContext = Depends(
                     require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    relation = _call(collab_edit.compare_version_vectors,
                     body.vector_a, body.vector_b)
    presence = _call(collab_edit.presence_status, body.peers,
                     space_id=space, now=body.now,
                     ttl_seconds=body.ttl_seconds)
    return {"relation": relation, "conflict": relation == "concurrent",
            "auto_merged": False, "presence": presence}


# ------------------------------------------------------------ 边缘就绪

class EdgeIn(SpaceIn):
    model: Dict[str, Any] = Field(default_factory=dict)
    device: Dict[str, Any] = Field(default_factory=dict)
    target: str = Field(default="local", max_length=32)


@router.post("/edge/readiness")
def edge_readiness_route(body: EdgeIn,
                         ctx: AccountContext = Depends(
                             require_account_principal)):
    _read_gate(ctx, body.space_id)
    return _call(edge_readiness.assess_edge_readiness,
                 model=body.model, device=body.device, target=body.target)


# ------------------------------------------------------------ 容量预算

class CapacityIn(SpaceIn):
    usage: Dict[str, Any] = Field(default_factory=dict)
    budgets: Dict[str, Any] = Field(default_factory=dict)


@router.post("/capacity/assess")
def capacity_assess(body: CapacityIn,
                    ctx: AccountContext = Depends(
                        require_account_principal)):
    _read_gate(ctx, body.space_id)
    if not body.budgets:
        raise HTTPException(status_code=422, detail="budgets required")
    return _call(capacity_budget.assess_capacity,
                 usage=body.usage, budgets=body.budgets)


# -------------------------------------------------------------- 灰度门

class CanaryIn(SpaceIn):
    metrics: Dict[str, Any] = Field(default_factory=dict)
    bypass_release_gate: bool = False


@router.post("/canary/decide")
def canary_decide(body: CanaryIn,
                  ctx: AccountContext = Depends(
                      require_account_principal)):
    _read_gate(ctx, body.space_id)
    if body.bypass_release_gate:
        # 灰度绝不绕正式包门：绕过请求直接拒绝，不产判定。
        raise HTTPException(
            status_code=422,
            detail="canary must not bypass the formal release gate")
    out = _call(canary_gate.decide_canary, body.metrics)
    out["bypasses_release_gate"] = False
    out["requires_formal_release_gate"] = True
    return out
