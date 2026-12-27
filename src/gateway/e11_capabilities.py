"""E11 五项产品面能力（Wave 5 D 线，服务端执行）。

1. 账号注销入口已随单人转向删除（无账号可注销，数据擦除走 owner 面）；
2. 按条目/按时间点恢复 ``POST /v1/accounts/restore/items``（导出清单
   补齐在 data_portability：决定规则/归档目标/Bot/企业知识库）；
3. 逐调用传输预告 ``POST /v1/privacy/transmission-preview``；
4. 第三方处理/保留告知（渠道契约派生视图随告知返回；服务商侧
   吊销与 Key 健康检查在 connect-apps 账号面）；
5. 自定义端点纳入出站登记视图（未登记主机明确告知逃出登记表）。

边界（法律审查未做）：不承诺完全隔离、撤销立即生效、一键全导出。
真账号/Key/服务商缺失时如实记未接入，不冒充 live；服务商侧吊销
只在有官方吊销端点且本地存有凭据时尝试，结果如实返回。
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from src.integrations.connection_center import PROVIDERS as _CONNECTOR_CONTRACT

from ..kernels.identity import get_identity_manager
from .account_context import (
    AccountContext,
    deny,
    require_account_principal,
)

logger = logging.getLogger(__name__)

accounts_router = APIRouter(prefix="/v1/accounts", tags=["accounts"], deprecated=True)
privacy_router = APIRouter(prefix="/v1/privacy", tags=["privacy"])


# --------------------------------------------------------------------------- #
# 2. 按条目 / 按时间点恢复
# --------------------------------------------------------------------------- #

class RestoreItemsRequest(BaseModel):
    categories: List[str] = Field(
        default_factory=list,
        description="memories / knowledge / decisions；空=全部可恢复类别",
    )
    since: str = Field("", description="只恢复 created_at >= since 的条目（ISO）")
    until: str = Field("", description="只恢复 created_at <= until 的条目（ISO）")
    item_ids: List[str] = Field(
        default_factory=list, description="只恢复这些条目 id；空=不按 id 限定"
    )
    memories: List[Dict[str, Any]] = Field(default_factory=list)
    knowledge: List[Dict[str, Any]] = Field(default_factory=list)
    decisions: List[Dict[str, Any]] = Field(default_factory=list)
    dry_run: bool = Field(False, description="只预览将恢复什么，不写入")


def _in_window(created_at: Any, since: str, until: str) -> bool:
    from src.common.restore_value import in_window

    return in_window(created_at, since, until)


def restore_items(
    context: AccountContext, payload: RestoreItemsRequest
) -> Dict[str, Any]:
    """把导出包中的选定条目恢复到当前账号（按条目/时间点筛选、去重）。

    只恢复记忆/知识库/决定规则三类可回导数据；会话/目标/员工/Bot
    是只读归档，如实列在 not_restorable，不假装能恢复。
    """
    from src.common.restore_value import (
        judged_dry_run, judged_item_id, judged_row_text, judged_window,
    )

    window = judged_window(payload.since, payload.until)
    if window is None:
        raise deny(
            400, "RESTORE_WINDOW_INVALID",
            "恢复时间范围不对：起止时间须是有效日期且开始不晚于结束。",
        )
    dry_run = judged_dry_run(payload.dry_run)
    categories = set(payload.categories) or {"memories", "knowledge", "decisions"}
    unknown = categories - {"memories", "knowledge", "decisions"}
    if unknown:
        raise deny(
            400, "RESTORE_CATEGORY_INVALID",
            f"不可恢复的类别：{', '.join(sorted(unknown))}；"
            "会话/目标/员工/Bot 为只读归档，不能按条目恢复。",
        )
    wanted_ids = set(payload.item_ids)
    selected: Dict[str, List[Dict[str, Any]]] = {}
    for category, rows in (
        ("memories", payload.memories),
        ("knowledge", payload.knowledge),
        ("decisions", payload.decisions),
    ):
        if category not in categories:
            selected[category] = []
            continue
        picked = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            item_id = judged_item_id(row)
            if wanted_ids and item_id not in wanted_ids:
                continue
            if not _in_window(row.get("created_at"), payload.since, payload.until):
                continue
            picked.append(row)
        selected[category] = picked

    preview = {k: len(v) for k, v in selected.items()}
    if dry_run:
        return {"ok": True, "dry_run": True, "selected": preview,
                "not_restorable": ["conversations", "goals", "employees", "bots"]}

    result: Dict[str, Any] = {"ok": True, "dry_run": False, "selected": preview}
    if selected["memories"]:
        from .data_portability import import_memories

        result["memories"] = import_memories(context, selected["memories"])
    if selected["knowledge"]:
        from .data_portability import import_knowledge

        result["knowledge"] = import_knowledge(context, selected["knowledge"])
    if selected["decisions"]:
        from .account_memory import list_decisions, record_decision

        existing = {
            (judged_row_text(d, "trigger"), judged_row_text(d, "action"))
            for d in list_decisions(context.principal)
        }
        imported = skipped = 0
        for row in selected["decisions"]:
            trigger = judged_row_text(row, "trigger")
            action = judged_row_text(row, "action") or judged_row_text(
                row, "decision")
            if not trigger or not action or (trigger, action) in existing:
                skipped += 1
                continue
            record_decision(
                context.principal, trigger=trigger, action=action,
                bot_id=judged_row_text(row, "bot_id"),
            )
            imported += 1
        result["decisions"] = {"imported": imported, "skipped": skipped}
    get_identity_manager().record_event(
        action="account.restore.items",
        actor=context.principal,
        target=context.principal,
        outcome="allowed",
        details={"selected": preview, "since": payload.since,
                 "until": payload.until, "item_ids": len(wanted_ids)},
    )
    result["not_restorable"] = ["conversations", "goals", "employees", "bots"]
    return result


# --------------------------------------------------------------------------- #
# 3/5. 逐调用传输预告 + 自定义端点登记视图
# --------------------------------------------------------------------------- #

class TransmissionPreviewRequest(BaseModel):
    host: str = Field("", max_length=500, description="目标主机或完整 base_url")
    provider: str = Field("", max_length=200, description="提供方名（可选）")
    model: str = Field("", max_length=200)
    message_chars: int = Field(0, ge=0)
    include_history: bool = True
    include_knowledge: bool = False
    include_memory: bool = False


def _host_of(value: Any) -> str:
    # Judged hostname or "" (preview-check): containers/control text
    # never repr-ride into the transmission notice.
    from src.common import preview_value as _pv

    return _pv.host_or_none(value) or ""


def transmission_preview(
    context: AccountContext, payload: TransmissionPreviewRequest
) -> Dict[str, Any]:
    """调用前预告：将向哪个第三方传什么。登记表为准，自定义端点明示。"""
    from src.common import preview_value as _pv
    from src.security.egress_registry import EGRESS_REGISTRY

    host = _host_of(getattr(payload, "host", None))
    entry = EGRESS_REGISTRY.get(host) if host else None
    # 自定义端点：查本账号登记的自定义端点主机（纳入登记视图）。
    custom_match = None
    try:
        from .a3s import list_custom_endpoints

        for endpoint in list_custom_endpoints(context.principal):
            if not isinstance(endpoint, dict):
                continue
            if host and _host_of(endpoint.get("base_url")) == host:
                custom_match = {
                    "endpoint_id": _pv.label_or_empty(
                        endpoint.get("id"), 128) or None,
                    "name": _pv.label_or_empty(endpoint.get("name"))
                    or None,
                    "base_url_host": host,
                }
                break
    except Exception:  # noqa: BLE001
        custom_match = None
    will_send = ["当前问题"]
    if _pv.flag_is_true(getattr(payload, "include_history", None)):
        will_send.append("最近对话")
    if _pv.flag_is_true(getattr(payload, "include_knowledge", None)):
        will_send.append("知识片段")
    if _pv.flag_is_true(getattr(payload, "include_memory", None)):
        will_send.append("记忆片段")
    will_send.append("系统提示")
    if entry is not None:
        notice = (
            f"将向 {host}（{entry.feature}）发送：{'、'.join(will_send)}。"
            f"登记表字段：{entry.fields}；是否含个人信息：{entry.personal_data}。"
        )
        registered = True
    elif custom_match is not None:
        notice = (
            f"将向自定义端点 {host} 发送：{'、'.join(will_send)}。"
            "该主机不在出站登记表内，是你自己配置的端点；"
            "其数据处理/保留政策由该端点运营方决定，本产品无法代为承诺。"
        )
        registered = False
    else:
        notice = (
            f"目标主机 {host or '（未提供）'} 不在出站登记表内，"
            "也未在你的自定义端点中登记；发送前请确认该第三方身份与政策。"
        )
        registered = False
    return {
        "host": host,
        "provider": _pv.label_or_empty(getattr(payload, "provider", None)),
        "model": _pv.label_or_empty(getattr(payload, "model", None)),
        "registered_in_egress_registry": registered,
        "custom_endpoint": custom_match,
        "will_send": will_send,
        "message_chars": _pv.message_chars_or_zero(
            getattr(payload, "message_chars", None)),
        "registry_entry": (
            {
                "feature": entry.feature,
                "trigger": entry.trigger,
                "fields": entry.fields,
                "personal_data": entry.personal_data,
                "default_state": entry.default_state,
            }
            if entry is not None else None
        ),
        "notice": notice,
    }


@privacy_router.post("/transmission-preview")
def transmission_preview_endpoint(
    payload: TransmissionPreviewRequest,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    return transmission_preview(context, payload)


@privacy_router.get("/egress-with-custom")
def egress_with_custom(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """出站登记表 + 本账号自定义端点（明确标注是否在登记表内）。"""
    from src.security.egress_registry import EGRESS_REGISTRY, grouped_egress

    from src.common import preview_value as _pv

    custom: List[Dict[str, Any]] = []
    try:
        from .a3s import list_custom_endpoints

        for endpoint in list_custom_endpoints(context.principal):
            if not isinstance(endpoint, dict):
                continue
            host = _host_of(endpoint.get("base_url"))
            custom.append({
                "endpoint_id": _pv.label_or_empty(
                    endpoint.get("id"), 128) or None,
                "name": _pv.label_or_empty(endpoint.get("name")) or None,
                "host": host,
                "registered_in_egress_registry": host in EGRESS_REGISTRY,
                "notice": (
                    "已在出站登记表内"
                    if host in EGRESS_REGISTRY
                    else "不在出站登记表内：自定义端点的数据处理/保留"
                         "由端点运营方决定"
                ),
            })
    except Exception:  # noqa: BLE001
        custom = []
    return {"registry": grouped_egress(), "custom_endpoints": custom}


# --------------------------------------------------------------------------- #
# 4. 第三方告知 / 服务商侧吊销 / Key 被吊销发现 / 渠道连接中心
# --------------------------------------------------------------------------- #

#: B28：渠道/吊销契约唯一权威是 integrations.connection_center.PROVIDERS；
#: 此处只派生视图，禁第二份字面登记（守卫 test_patch2_b23_b28）。
CHANNEL_SERVICES: Dict[str, Dict[str, Any]] = {
    service_id: {
        "display_name": meta["display_name"],
        "auth_method": meta["auth_method"],
        "revoke_path": meta["revoke_path"],
        "provider_revoke_supported": meta["provider_revoke_supported"],
    }
    for service_id, meta in _CONNECTOR_CONTRACT.items()
    if meta.get("channel")
}

#: 有官方吊销端点的 OAuth 服务商（派生自契约 revoke_url）。
PROVIDER_REVOKE_URLS: Dict[str, str] = {
    service_id: meta["revoke_url"]
    for service_id, meta in _CONNECTOR_CONTRACT.items()
    if meta.get("revoke_url")
}


@privacy_router.get("/third-party-notices")
def third_party_notices(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """第三方数据处理/保留告知：登记表为单一事实来源，不另写一套。"""
    from src.security.egress_registry import grouped_egress

    return {
        "notice": (
            "以下为本产品可能向第三方发送数据的登记清单（触发条件、字段、"
            "是否含个人信息）。第三方如何处理与保留你的数据由各服务商"
            "政策决定；本产品不代为承诺其保留期限。自定义端点不在登记表"
            "内时见 /v1/privacy/egress-with-custom 的明确标注。"
        ),
        "registry": grouped_egress(),
        "channels": CHANNEL_SERVICES,
    }


__all__ = [
    "CHANNEL_SERVICES",
    "PROVIDER_REVOKE_URLS",
    "accounts_router",
    "privacy_router",
    "restore_items",
    "third_party_notices",
    "transmission_preview",
]
