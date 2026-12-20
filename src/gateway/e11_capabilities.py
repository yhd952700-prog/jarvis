"""E11 五项产品面能力（Wave 5 D 线，服务端执行）。

1. 用户侧账号注销入口 ``POST /v1/accounts/me/delete-account``；
2. 按条目/按时间点恢复 ``POST /v1/accounts/restore/items``（导出清单
   补齐在 data_portability：决定规则/归档目标/Bot/企业知识库）；
3. 逐调用传输预告 ``POST /v1/privacy/transmission-preview``；
4. 第三方处理/保留告知 + 服务商侧吊销 + API-Key 被吊销主动发现 +
   WhatsApp/Telegram/X 连接中心条目；
5. 自定义端点纳入出站登记视图（未登记主机明确告知逃出登记表）。

边界（法律审查未做）：不承诺完全隔离、撤销立即生效、一键全导出。
真账号/Key/服务商缺失时如实记未接入，不冒充 live；服务商侧吊销
只在有官方吊销端点且本地存有凭据时尝试，结果如实返回。
"""
from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import urlparse

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..kernels.identity import _accounts, get_identity_manager
from .account_context import (
    AccountContext,
    deny,
    require_account_principal,
    require_write_account_principal,
)

logger = logging.getLogger(__name__)

accounts_router = APIRouter(prefix="/v1/accounts", tags=["accounts"], deprecated=True)
privacy_router = APIRouter(prefix="/v1/privacy", tags=["privacy"])
connection_router = APIRouter(
    prefix="/v1/connection-center", tags=["connection-center"]
)


# --------------------------------------------------------------------------- #
# 1. 用户侧账号注销
# --------------------------------------------------------------------------- #

class DeleteAccountRequest(BaseModel):
    confirm: bool = Field(False, description="必须显式传 true")
    current_password: str = Field("", description="当前密码（有凭据时必填）")
    erase_data: bool = Field(
        True, description="注销时一并删除个人数据（默认是）"
    )


@accounts_router.post("/me/delete-account")
def delete_my_account(
    payload: DeleteAccountRequest,
    # 自助权利：只读成员也能注销自己（confirm+当前密码双重确认）。
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """注销自己的账号：删数据（可选）→ 状态置 deleted → 删凭据 → 吊销令牌。

    根账号是账号树锚点，不可自助注销（须先转移/处理整棵树）；
    仍有下级账号时拒绝，避免下级账号失去管理者。审计/用量账本保留
    并如实说明（与 account_erasure 口径一致）。
    """
    if not payload.confirm:
        raise deny(
            400, "ACCOUNT_DELETE_CONFIRM_REQUIRED",
            "注销账号不可逆，请显式确认（confirm: true）。",
        )
    if context.is_root:
        raise deny(
            409, _accounts.CODE_DELETE_ROOT_FORBIDDEN,
            "根账号是账号树锚点，不能自助注销；请先处理整棵账号树。",
        )
    if len(context.subtree) > 1:
        raise deny(
            409, _accounts.CODE_DELETE_HAS_CHILDREN,
            "该账号仍有关联的其他账号，请先处理关联账号。",
        )
    # 有登录凭据时必须验当前密码：令牌被盗不能静默注销。
    try:
        from .auth import resolve_secret_store, verify_credential

        record = resolve_secret_store().credential_for(context.principal)
    except Exception:  # noqa: BLE001 - 凭据后端不可用时不放行注销
        record = None
        raise deny(503, "ACCOUNT_DELETE_UNAVAILABLE", "凭据校验暂不可用，请稍后重试。")
    if record and not verify_credential(payload.current_password or "", record):
        raise deny(400, "ACCOUNT_CURRENT_PASSWORD_REJECTED", "当前密码不正确")

    erased: Dict[str, Any] = {}
    if payload.erase_data:
        from .account_erasure import erase_my_data

        erased = erase_my_data(context, dry_run=False).get("deleted") or {}
    manager = get_identity_manager()
    deleted = manager.delete_own_account(context.principal)
    if not deleted:
        raise deny(409, "ACCOUNT_DELETE_FAILED", "账号注销失败，账号状态未变更。")
    # 删除登录凭据（best-effort，失败如实标注，不假装已删）。
    credential_removed = False
    try:
        from .auth import resolve_secret_store

        credential_removed = bool(
            resolve_secret_store().remove_credential(context.principal)
        )
    except Exception:  # noqa: BLE001
        logger.warning("delete account: credential removal failed", exc_info=True)
    manager.record_event(
        action="account.self_delete",
        actor=context.principal,
        target=context.principal,
        outcome="allowed",
        details={
            "erase_data": bool(payload.erase_data),
            "erased": erased,
            "credential_removed": credential_removed,
        },
    )
    return {
        "ok": True,
        "principal": context.principal,
        "status": "deleted",
        "erased": erased,
        "credential_removed": credential_removed,
        "retained": {
            "audit_events": "审计事件保留（只记动作与条数，不记内容）。",
            "usage_ledger": "用量账本保留（计费与审计记录，不含对话内容）。",
            "backups": "已生成的备份包内数据随备份保留期自然过期，"
                       "注销不单独抹除备份包（保留制度待定稿公布）。",
        },
        "notice": "账号已注销，当前登录凭据已失效。",
    }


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
    stamp = str(created_at or "").strip()
    if since and (not stamp or stamp < since):
        return False
    if until and (not stamp or stamp > until):
        return False
    return True


def restore_items(
    context: AccountContext, payload: RestoreItemsRequest
) -> Dict[str, Any]:
    """把导出包中的选定条目恢复到当前账号（按条目/时间点筛选、去重）。

    只恢复记忆/知识库/决定规则三类可回导数据；会话/目标/员工/Bot
    是只读归档，如实列在 not_restorable，不假装能恢复。
    """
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
            item_id = str(
                row.get("id") or row.get("document_id") or row.get("decision_id") or ""
            )
            if wanted_ids and item_id not in wanted_ids:
                continue
            if not _in_window(row.get("created_at"), payload.since, payload.until):
                continue
            picked.append(row)
        selected[category] = picked

    preview = {k: len(v) for k, v in selected.items()}
    if payload.dry_run:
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
            (str(d.get("trigger") or ""), str(d.get("action") or ""))
            for d in list_decisions(context.principal)
        }
        imported = skipped = 0
        for row in selected["decisions"]:
            trigger = str(row.get("trigger") or "").strip()
            action = str(row.get("action") or row.get("decision") or "").strip()
            if not trigger or not action or (trigger, action) in existing:
                skipped += 1
                continue
            record_decision(
                context.principal, trigger=trigger, action=action,
                bot_id=str(row.get("bot_id") or ""),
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


@accounts_router.post("/restore/items")
def restore_items_endpoint(
    payload: RestoreItemsRequest,
    # 自助权利：恢复只写本人账号，只读成员亦可。
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    return restore_items(context, payload)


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


def _host_of(value: str) -> str:
    raw = str(value or "").strip().lower()
    if "://" in raw:
        return (urlparse(raw).hostname or "").lower()
    return raw.split("/")[0].split(":")[0]


def transmission_preview(
    context: AccountContext, payload: TransmissionPreviewRequest
) -> Dict[str, Any]:
    """调用前预告：将向哪个第三方传什么。登记表为准，自定义端点明示。"""
    from src.security.egress_registry import EGRESS_REGISTRY

    host = _host_of(payload.host)
    entry = EGRESS_REGISTRY.get(host) if host else None
    # 自定义端点：查本账号登记的自定义端点主机（纳入登记视图）。
    custom_match = None
    try:
        from .a3s import list_custom_endpoints

        for endpoint in list_custom_endpoints(context.principal):
            if _host_of(str(endpoint.get("base_url") or "")) == host and host:
                custom_match = {
                    "endpoint_id": endpoint.get("id"),
                    "name": endpoint.get("name"),
                    "base_url_host": host,
                }
                break
    except Exception:  # noqa: BLE001
        custom_match = None
    will_send = ["当前问题"]
    if payload.include_history:
        will_send.append("最近对话")
    if payload.include_knowledge:
        will_send.append("知识片段")
    if payload.include_memory:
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
        "provider": payload.provider,
        "model": payload.model,
        "registered_in_egress_registry": registered,
        "custom_endpoint": custom_match,
        "will_send": will_send,
        "message_chars": payload.message_chars,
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

    custom: List[Dict[str, Any]] = []
    try:
        from .a3s import list_custom_endpoints

        for endpoint in list_custom_endpoints(context.principal):
            host = _host_of(str(endpoint.get("base_url") or ""))
            custom.append({
                "endpoint_id": endpoint.get("id"),
                "name": endpoint.get("name"),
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

#: 渠道类连接（WhatsApp/Telegram/X）：连接中心条目与撤销路径。
CHANNEL_SERVICES: Dict[str, Dict[str, Any]] = {
    "whatsapp": {
        "display_name": "WhatsApp（Twilio Business）",
        "auth_method": "api_key",
        "revoke_path": "连接中心撤销删本地凭据；Twilio 侧请在 Twilio 控制台吊销 Auth Token",
        "provider_revoke_supported": False,
    },
    "telegram": {
        "display_name": "Telegram Bot",
        "auth_method": "bot_token",
        "revoke_path": "连接中心撤销删本地凭据并停用渠道；Bot Token 请在 @BotFather 吊销",
        "provider_revoke_supported": False,
    },
    "x": {
        "display_name": "X（Twitter）",
        "auth_method": "oauth_authorization_code",
        "revoke_path": "连接中心撤销删本地凭据；X 侧请在 X 设置的已授权应用中撤销",
        "provider_revoke_supported": False,
    },
}

#: 有官方吊销端点的 OAuth 服务商（尝试服务商侧吊销，失败如实返回）。
PROVIDER_REVOKE_URLS: Dict[str, str] = {
    "google-drive": "https://oauth2.googleapis.com/revoke",
    "gmail": "https://oauth2.googleapis.com/revoke",
    "github": "https://api.github.com/applications/{client_id}/grant",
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


@connection_router.get("/channels")
def channel_connections(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """WhatsApp/Telegram/X 在连接中心的状态（未接入如实标注）。"""
    from .connection_center import get_center

    center = get_center()
    entries = []
    for service_id, meta in CHANNEL_SERVICES.items():
        entry = center.ensure_entry(service_id)
        entries.append({
            **entry,
            "display_name": meta["display_name"],
            "auth_method": meta["auth_method"],
            "revoke_path": meta["revoke_path"],
            "provider_revoke_supported": meta["provider_revoke_supported"],
            "live": entry.get("status") == "connected",
            "not_connected_note": (
                None if entry.get("status") == "connected"
                else "未接入：无真实账号凭据，不冒充已连接"
            ),
        })
    return {"channels": entries}


def provider_side_revoke(
    service_id: str,
    *,
    transport: Optional[Callable[..., int]] = None,
) -> Dict[str, Any]:
    """尝试服务商侧吊销。无官方端点/无凭据/失败都如实返回，不假装成功。"""
    from .connection_center import get_center

    center = get_center()
    entry = center.ensure_entry(service_id)
    if entry.get("status") != "connected":
        return {"service_id": service_id, "provider_revoke": "not_connected",
                "detail": "本地无已连接凭据，未调用服务商吊销"}
    revoke_url = PROVIDER_REVOKE_URLS.get(service_id)
    if not revoke_url:
        return {"service_id": service_id, "provider_revoke": "unsupported",
                "detail": "该服务商无可用官方吊销端点或需在其控制台手动吊销；"
                          "本地撤销只删本地凭据"}
    # 取本地凭据尝试吊销（不打印、不回显）。
    token = ""
    try:
        from src.integrations.connection_center import vault_id_for

        # secret-space-ui 收敛：按条目归属读 vault，不不限域取凭据
        own = entry.get("ownership") or {}
        try:
            raw = center.vault.get(
                vault_id_for(service_id), space_id=own.get("space_id") or "")
        except TypeError:  # 旧式注入 vault 无 space_id kwarg
            raw = center.vault.get(vault_id_for(service_id))
        token = str(raw or "")
    except Exception:  # noqa: BLE001
        token = ""
    if not token:
        return {"service_id": service_id, "provider_revoke": "no_credential",
                "detail": "本地凭据不可读，未调用服务商吊销"}
    if transport is None:
        def transport(url: str, token_value: str) -> int:  # noqa: F811
            import urllib.parse
            import urllib.request

            data = urllib.parse.urlencode({"token": token_value}).encode()
            request = urllib.request.Request(url, data=data, method="POST")
            try:
                with urllib.request.urlopen(request, timeout=10) as response:
                    return int(response.status)
            except urllib.error.HTTPError as exc:  # noqa: F821
                return int(exc.code)

    try:
        status = transport(revoke_url, token)
    except Exception as exc:  # noqa: BLE001
        return {"service_id": service_id, "provider_revoke": "failed",
                "detail": f"服务商吊销调用失败：{type(exc).__name__}"}
    ok = 200 <= int(status) < 300
    return {"service_id": service_id,
            "provider_revoke": "succeeded" if ok else "failed",
            "provider_status": int(status)}


@connection_router.post("/{service_id}/revoke-with-provider")
def revoke_with_provider(
    service_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """先尝试服务商侧吊销，再删本地凭据；两段结果分别如实返回。"""
    from .connection_center import get_center

    provider_result = provider_side_revoke(service_id)
    local = get_center().revoke(service_id, actor=context.principal)
    get_identity_manager().record_event(
        action="connection.revoke_with_provider",
        actor=context.principal,
        target=service_id,
        outcome="allowed",
        details={"provider_revoke": provider_result.get("provider_revoke")},
    )
    return {"ok": True, "provider": provider_result, "local": local,
            "notice": "本地撤销不保证服务商侧已失效；以 provider 结果为准。"}


def verify_connection(
    service_id: str,
    *,
    transport: Optional[Callable[[str], int]] = None,
) -> Dict[str, Any]:
    """主动发现 API-Key/token 被服务商侧吊销：探活 401/403 即置 invalid。

    无凭据/未连接如实返回；网络失败不误判为吊销。
    """
    from .connection_center import get_center

    center = get_center()
    entry = center.ensure_entry(service_id)
    if entry.get("status") != "connected":
        return {"service_id": service_id, "status": entry.get("status"),
                "revoked_suspected": False, "detail": "未连接，无可验证凭据"}
    if transport is None:
        return {"service_id": service_id, "status": entry.get("status"),
                "revoked_suspected": False,
                "detail": "未配置探活传输，未做服务商侧验证（不冒充已验证）"}
    try:
        status = int(transport(service_id))
    except Exception as exc:  # noqa: BLE001
        return {"service_id": service_id, "status": entry.get("status"),
                "revoked_suspected": False,
                "detail": f"探活失败（网络类），不判定吊销：{type(exc).__name__}"}
    if status in (401, 403):
        center.revoke(service_id, actor="system:verify")
        return {"service_id": service_id, "status": "invalid",
                "revoked_suspected": True,
                "detail": f"服务商返回 {status}，凭据疑似已被吊销，已置失效"}
    return {"service_id": service_id, "status": entry.get("status"),
            "revoked_suspected": False, "provider_status": status}


@connection_router.post("/{service_id}/verify")
def verify_connection_endpoint(
    service_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    return verify_connection(service_id)


__all__ = [
    "CHANNEL_SERVICES",
    "accounts_router",
    "connection_router",
    "privacy_router",
    "provider_side_revoke",
    "restore_items",
    "transmission_preview",
    "verify_connection",
]
