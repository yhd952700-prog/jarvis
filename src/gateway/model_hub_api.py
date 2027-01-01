"""Model Hub 真实后端 API（D 线第 2 步）。

端点见 D 线契约 SPEC §2.2，另加订阅预设/授权与 resolve。
凭证 write-only：api_key/token 只进 SecretStore，响应永不回显。
挂载时在 main.py 套 _require_human；fullaudit-F3 起端点内再加账号门控：
Provider/模型/global-default 管理面仅根账号（含零账号本地会话），成员
仅可读自己员工的绑定；带 ?space_id= 时员工不在该 Space 一律 404。
"""

from __future__ import annotations

import re
import threading
import time
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field, StrictBool

from ..model_hub import discovery as _discovery
from ..model_hub import oauth as _oauth
from ..model_hub.service import (PROTOCOLS, BindingInvalidError,
                                 ModelHubError, ModelHubService,
                                 provider_defaults)
from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from .golden_gate_http import enforce_golden_gate
from .idempotency import idempotent_response
from .space_guard import (own_bot_ids, require_agent_admin,
                          require_agent_read, require_existing_space,
                          require_owner_admin, space_bot_ids_owned)

router = APIRouter(tags=["model-hub"])

_lock = threading.Lock()
_service: Optional[ModelHubService] = None


def get_service() -> ModelHubService:
    global _service
    with _lock:
        if _service is None:
            _service = ModelHubService()
        return _service


def _err(exc: ModelHubError) -> HTTPException:
    status = 404 if exc.__class__.__name__ == "NotFoundError" else 400
    if exc.__class__.__name__ == "ConflictError":
        status = 409
    if exc.__class__.__name__ == "SpaceIsolationError":
        status = 403
    return HTTPException(status_code=status, detail=exc.to_envelope())


class ProviderCreate(BaseModel):
    display_name: str
    adapter_type: str
    protocol: Optional[str] = None  # 省略时按 adapter_type 补官方默认
    base_url: Optional[str] = None
    auth_kind: str = "api_key"
    is_mock: bool = False
    oauth_config: Optional[Dict[str, Any]] = None
    api_key: Optional[str] = None  # write-only
    account_label: Optional[str] = None
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    agent_id: Optional[str] = None


class ProviderPatch(BaseModel):
    display_name: Optional[str] = None
    base_url: Optional[str] = None
    protocol: Optional[str] = None
    oauth_config: Optional[Dict[str, Any]] = None
    api_key: Optional[str] = None  # write-only，更新默认账号凭证
    status: Optional[str] = None
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    agent_id: Optional[str] = None


class AccountCreate(BaseModel):
    label: str
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    agent_id: Optional[str] = None
    api_key: Optional[str] = None


class ModelCreate(BaseModel):
    upstream_model_id: str
    display_name: Optional[str] = None
    account_id: Optional[str] = None
    capabilities: Optional[Dict[str, Any]] = None
    capability_source: str = "unknown"
    context_length: Optional[int] = None
    pricing: Optional[Dict[str, Any]] = None
    enabled: bool = True
    source: str = "manual"


class ModelPatch(BaseModel):
    display_name: Optional[str] = None
    enabled: Optional[bool] = None
    capabilities: Optional[Dict[str, Any]] = None
    context_length: Optional[int] = None
    pricing: Optional[Dict[str, Any]] = None


class GlobalDefaultPut(BaseModel):
    model_pk: Optional[str] = None
    # 省略=保持原全局备用；显式 null=清除（用 model_fields_set 区分）
    fallback_model_pk: Optional[str] = None


class DiscoverPreview(BaseModel):
    """保存前预览发现：Key 只用于本次请求，不落库、不回显。"""
    adapter_type: str = "openai_compatible"
    protocol: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None  # write-only，瞬态使用后即弃


class BindingPut(BaseModel):
    mode: str = "inherit_global"
    default_model_pk: Optional[str] = None
    fallback_model_pk: Optional[str] = None
    fallback_policy: str = "on_error"
    task_rules: List[Dict[str, Any]] = Field(default_factory=list)


class OAuthStart(BaseModel):
    preset_id: Optional[str] = None
    custom: Optional[Dict[str, Any]] = None
    client_id: Optional[str] = None
    redirect_uri: str = ""
    # 授权成功后建 provider 用；发起时一并绑定进 pending，callback
    # 不再接受临时改配置（防 state 被挪用到别的端点/供应商）。
    display_name: Optional[str] = None
    base_url: Optional[str] = None
    protocol: Optional[str] = None
    # Secret 空间归属：发起时绑定进 pending，callback 不得改绑；
    # 省略=global_legacy（标注未隔离，不冒充）。
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    agent_id: Optional[str] = None


class OAuthCallback(BaseModel):
    code: str = ""
    state: str
    # 以下字段仅作一致性核对：与 pending 发起记录不一致即拒绝，
    # 真正兑换用的是 pending 里绑定的配置。
    preset_id: Optional[str] = None
    custom: Optional[Dict[str, Any]] = None
    client_id: Optional[str] = None
    redirect_uri: str = ""
    display_name: Optional[str] = None
    base_url: Optional[str] = None
    protocol: Optional[str] = None
    # 归属仅作一致性核对：与 pending 发起记录不一致即拒绝。
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    agent_id: Optional[str] = None
    # 官方授权页拒绝/出错时回调带 error（如 access_denied）。
    error: Optional[str] = None
    error_description: Optional[str] = None


class OidcDiscover(BaseModel):
    issuer_url: str


# OAuth 进行中状态（state -> 发起记录），仅内存、TTL 10 分钟、
# 用后即删（一次性，防重放）、有上限防无限增长。
_PENDING_TTL_SECONDS = 600
_PENDING_MAX = 32
_pending_oauth: Dict[str, Dict[str, Any]] = {}
_pending_lock = threading.Lock()


def _validate_ownership_fields(space_id, company_id, agent_id,
                               check_exists: bool = True):
    """归属三字段 -> normalize dict/None；形态错 400 bad_ownership；
    Space 不存在 404 company_or_space_not_found、员工不存在/跨 Space 404 agent_not_found；company 配对不
    一致 403 space_isolation。check_exists=False 仅供 OAuth
    callback claimed 一致性核对（假 claimed 走 state_mismatch，
    不在此泄漏/改码）；pending 归属在发起时已校验存在。"""
    from src.security.secret_store import normalize_ownership
    try:
        meta = normalize_ownership({"space_id": space_id,
                                    "company_id": company_id,
                                    "agent_id": agent_id})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"error": {
            "code": "bad_ownership", "message": str(exc)}}) from exc
    if meta and check_exists:
        from src.company_space import (
            IsolationError, assert_ownership_space_exists)
        try:
            assert_ownership_space_exists(meta)
        except LookupError as exc:
            if str(exc) == "agent_not_found":
                raise HTTPException(status_code=404, detail={"error": {
                    "code": "agent_not_found",
                    "message": "找不到该员工，或员工不在该 Space"}}) from None
            raise HTTPException(status_code=404, detail={"error": {
                "code": "company_or_space_not_found",
                "message": "找不到该公司/Space"}}) from None
        except IsolationError as exc:
            raise HTTPException(status_code=403, detail={"error": {
                "code": "space_isolation",
                "message": str(exc)}}) from exc
    return meta


def _custom_cfg(raw: Optional[Dict[str, Any]]):
    return _oauth.custom_config_from_dict(raw)


def _prune_pending(now: float) -> None:
    # oauth-check-b: tampered pending records drop, never crash
    # pruning (one bad record must not DoS every oauth start) and
    # a future created_at never extends the TTL.
    from src.common.oauth_value import pending_created_or_none

    # oauth-check-c: evil-dict records drop whole (exact dict),
    # never crash pruning; full record shape judged at callback.
    for state, rec in list(_pending_oauth.items()):
        created = pending_created_or_none(
            rec.get("created_at") if type(rec) is dict else None, now)
        if created is None or now - created > _PENDING_TTL_SECONDS:
            _pending_oauth.pop(state, None)
    while len(_pending_oauth) >= _PENDING_MAX:
        oldest = min(
            _pending_oauth,
            key=lambda s: pending_created_or_none(
                _pending_oauth[s].get("created_at")
                if type(_pending_oauth[s]) is dict else None, now) or now)
        _pending_oauth.pop(oldest, None)


def _provider_bound_agents(svc: ModelHubService, provider_id: str) -> list[str]:
    """默认模型在该 provider、且无异 provider 备用模型的员工。

    模型断连 offline 生产者的归属面：有备用模型（fallback 在别的
    provider）还能干活，不标 offline；inherit_global 员工按全局
    默认/备用判定。解析不出的一律不归属、不猜。
    """
    try:
        provider_of = {
            str(m.get("model_pk") or ""): str(m.get("provider_id") or "")
            for m in svc.list_models()
        }
        global_default = svc.get_global_default()
        global_pk = global_default.get("model_pk")
        global_fallback_pk = global_default.get("fallback_model_pk")
        affected: list[str] = []
        for binding in svc.list_bindings():
            default_pk = binding.get("default_model_pk") or global_pk
            fallback_pk = binding.get("fallback_model_pk") or global_fallback_pk
            if provider_of.get(str(default_pk or "")) != provider_id:
                continue
            fallback_provider = provider_of.get(str(fallback_pk or ""))
            if fallback_provider and fallback_provider != provider_id:
                continue
            agent_id = str(binding.get("agent_id") or "").strip()
            if agent_id:
                affected.append(agent_id)
        return affected
    except Exception:  # noqa: BLE001 - 状态面故障不拖垮模型管理
        return []


def _apply_provider_connection(agent_ids: list[str], ok: bool) -> None:
    """真实连接结果 -> 吉祥物 offline/idle（无定时器、不踩锁定态）。

    断连发 connection.lost（锁定态由引擎拦截，如 awaiting 不被
    offline 覆盖）；恢复只对当前 offline 的员工发
    connection.restored，绝不把 working 的员工打回 idle。
    """
    if not agent_ids:
        return
    try:
        from src.avatar_state import AvatarState
        from src.avatar_state_adapters import (
            get_avatar_engine,
            notify_connection_lost,
            notify_connection_restored,
        )

        for agent_id in agent_ids:
            if ok:
                state = get_avatar_engine().snapshot(agent_id).state
                if state is AvatarState.OFFLINE:
                    notify_connection_restored(agent_id)
            else:
                notify_connection_lost(agent_id)
    except Exception:  # noqa: BLE001 - 状态面故障不拖垮模型管理
        pass


def _notify_provider_connection(svc: ModelHubService, provider_id: str,
                                ok: bool) -> None:
    _apply_provider_connection(_provider_bound_agents(svc, provider_id), ok)


class AutoPickRequest(BaseModel):
    task_text: str = Field(min_length=1, max_length=2000)
    context: str = Field(default="", max_length=2000)


class AutoPickSettingsRequest(BaseModel):
    enabled: StrictBool


@router.get("/api/v2/model-hub/presets")
def provider_presets(context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    """厂商预设只读面（B23 等价面：旧 GET /v1/models/presets 已删，
    预设表唯一源 src.ai.vendor_presets，永不带 Key）。"""
    _ = context  # 读面：已登录人类可读（旧面同口径），写面才 owner。
    from ..ai.vendor_presets import provider_presets_payload

    return provider_presets_payload()


class CustomPresetPayload(BaseModel):
    id: str = Field(..., min_length=1, max_length=64)
    label: str = Field(..., min_length=1, max_length=128)
    base_url: str = Field(..., max_length=512)
    model: str = Field(..., min_length=1, max_length=128)
    hint: Optional[str] = Field("", max_length=512)


@router.post("/api/v2/model-hub/presets/custom")
def register_preset(body: CustomPresetPayload,
                    context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    """新厂商预设注册（B23 等价面：旧 POST /v1/models/presets/custom
    已删；校验与内置表同源，预设永不带 Key）。"""
    require_owner_admin(context)
    from ..ai.vendor_presets import register_custom_preset

    try:
        preset = register_custom_preset(body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"preset": {**preset, "provider": "openai", "requires_api_key": True}}


@router.post("/api/v2/model-hub/auto-pick")
def auto_pick(body: AutoPickRequest,
              context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    """自动选模型试算（B23 等价面：旧 POST /v1/models/auto-pick 已删；
    选型判定仍 TS 核心 model.pick 唯一权威，只试算不调用模型）。"""
    _ = context  # 试算读面：已登录人类可试算（旧面同口径）。
    from ..ai.auto_pick import pick_model

    return pick_model(body.task_text, context=body.context or None)


@router.get("/api/v2/model-hub/auto-pick/settings")
def get_auto_pick_settings_endpoint(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    _ = context
    from ..ai.auto_pick import get_auto_pick_settings

    return get_auto_pick_settings()


@router.put("/api/v2/model-hub/auto-pick/settings")
def put_auto_pick_settings_endpoint(
    body: AutoPickSettingsRequest,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    require_owner_admin(context)
    from ..ai.auto_pick import set_auto_pick_settings

    return set_auto_pick_settings(body.enabled)


@router.get("/api/v2/model-hub/subscription-presets")
def subscription_presets(context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    return {"presets": _oauth.list_subscription_presets(),
            "custom_oauth_supported": True}


@router.post("/api/v2/model-hub/oauth/start")
def oauth_start(body: OAuthStart, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    ownership = _validate_ownership_fields(
        body.space_id, body.company_id, body.agent_id)
    if body.protocol and body.protocol not in PROTOCOLS:
        raise HTTPException(status_code=400, detail={"error": {
            "code": "invalid_config",
            "message": f"协议不合法：{body.protocol!r}。"}})
    state = _oauth.generate_state()
    verifier = _oauth.generate_code_verifier()
    try:
        url = _oauth.build_authorization_url(
            preset_id=body.preset_id, custom=_custom_cfg(body.custom),
            client_id=body.client_id, redirect_uri=body.redirect_uri,
            state=state, code_challenge=_oauth.code_challenge_s256(verifier))
    except _oauth.OAuthError as exc:
        raise HTTPException(status_code=400,
                            detail={"error": {"code": exc.code, "message": str(exc)}})
    now = time.time()
    with _pending_lock:
        _prune_pending(now)
        _pending_oauth[state] = {
            "verifier": verifier, "created_at": now,
            "preset_id": body.preset_id, "custom": body.custom,
            "client_id": body.client_id, "redirect_uri": body.redirect_uri,
            "display_name": body.display_name, "base_url": body.base_url,
            "protocol": body.protocol, "ownership": ownership,
        }
    from src.security.secret_store import ownership_view
    return {"authorization_url": url, "state": state,
            "expires_in": _PENDING_TTL_SECONDS,
            "ownership": ownership_view(ownership)}


_SAFE_OAUTH_ERROR_RE = re.compile(r"^[a-z0-9_\-]{1,64}$")


@router.post("/api/v2/model-hub/oauth/callback")
def oauth_callback(body: OAuthCallback, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    with _pending_lock:
        pending = _pending_oauth.pop(body.state, None)
    from src.common.oauth_value import pending_record_or_none

    pending = pending_record_or_none(pending, time.time())
    created_at = pending["created_at"] if pending else None
    if pending is None or created_at is None:
        raise HTTPException(status_code=400, detail={"error": {
            "code": "invalid_state",
            "message": "授权状态无效或已被使用，请重新发起订阅连接。"}})
    if time.time() - created_at > _PENDING_TTL_SECONDS:
        raise HTTPException(status_code=400, detail={"error": {
            "code": "state_expired",
            "message": "授权已超时（10 分钟），请重新发起订阅连接。"}})
    # 官方页拒绝/出错：诚实呈现，不建 provider、不假装连接。
    if body.error:
        upstream = body.error if _SAFE_OAUTH_ERROR_RE.match(body.error) else "unknown"
        message = ("你在官方授权页取消了授权，订阅未连接。"
                   if upstream == "access_denied"
                   else f"官方授权未完成（上游错误码：{upstream}），订阅未连接。")
        raise HTTPException(status_code=400, detail={"error": {
            "code": "oauth_denied" if upstream == "access_denied" else "oauth_error",
            "message": message}})
    # 配置以发起记录为准；回调携带的配置与发起不一致即拒绝
    # （state 不能被挪用到别的供应商/token 端点）。
    claimed_ownership = None
    if (body.space_id is not None or body.company_id is not None
            or body.agent_id is not None):
        claimed_ownership = _validate_ownership_fields(
            body.space_id, body.company_id, body.agent_id,
            check_exists=False)
    mismatched = (
        (body.preset_id and body.preset_id != pending["preset_id"])
        or (body.client_id and body.client_id != pending["client_id"])
        or (body.redirect_uri and body.redirect_uri != pending["redirect_uri"])
        or (body.custom and body.custom != pending["custom"])
        or (claimed_ownership is not None
            and claimed_ownership != pending.get("ownership"))
        or (body.space_id == "" and pending.get("ownership"))
    )
    if mismatched:
        raise HTTPException(status_code=400, detail={"error": {
            "code": "state_mismatch",
            "message": "回调配置与发起授权时不一致，已拒绝，请重新发起。"}})
    if not body.code:
        raise HTTPException(status_code=400, detail={"error": {
            "code": "missing_code", "message": "回调缺少授权码，请重新发起。"}})

    svc = get_service()
    preset_id = pending["preset_id"]
    preset = _oauth.get_subscription_preset(preset_id) if preset_id else None
    adapter_type = preset_id or "custom"
    name = (pending["display_name"]
            or (pending["custom"] or {}).get("name")
            or (preset.display_name if preset else adapter_type))
    protocol = pending["protocol"] or (preset.protocol if preset else "openai_chat")
    base_url = pending["base_url"] or (preset.default_base_url if preset else None)
    # pending Space 发起后被删：兑换前拒绝，零落库（不先换 token
    # 再发现归属假绑定）。
    _pend_own = pending.get("ownership") or {}
    if _pend_own:
        _validate_ownership_fields(
            _pend_own.get("space_id"), _pend_own.get("company_id"),
            _pend_own.get("agent_id"))
    # 先兑换、成功才建 provider：兑换失败零孤儿。token 束先落
    # staging 键，建号后搬到账号 credential_ref 并删 staging。
    # Secret-name judgement reads ``oauth-<hex>`` as a labelled
    # credential value and refuses it, so the staging key must
    # not carry the oauth label beside the random suffix.
    staging_name = f"model_hub:staging:{uuid.uuid4().hex}"
    try:
        result = _oauth.exchange_code(
            preset_id=preset_id, custom=_custom_cfg(pending["custom"]),
            client_id=pending["client_id"],
            redirect_uri=pending["redirect_uri"],
            code=body.code, code_verifier=pending["verifier"],
            secret_store=svc.secret_store, secret_name=staging_name)
        # staging 键无归属（legacy）：以无 Space 上下文读，不不限域
        try:
            bundle_raw = svc.secret_store.get(staging_name, space_id="")
        except TypeError:  # 旧式注入 store
            bundle_raw = svc.secret_store.get(staging_name)
        ownership = pending.get("ownership") or {}
        provider = svc.create_provider(
            display_name=name, adapter_type=adapter_type, protocol=protocol,
            base_url=base_url, auth_kind="subscription_oauth",
            oauth_config={"preset_id": preset_id, "custom": pending["custom"],
                          "client_id": pending["client_id"],
                          "redirect_uri": pending["redirect_uri"]},
            space_id=ownership.get("space_id"),
            company_id=ownership.get("company_id"),
            agent_id=ownership.get("agent_id"))
        account = provider["accounts"][0]
        try:
            if not bundle_raw:
                raise _oauth.OAuthError(
                    "no_credential", "兑换后凭证不可用，请重新授权。")
            try:
                svc.secret_store.set(
                    svc.credential_ref(account["account_id"]), bundle_raw,
                    ownership=pending.get("ownership"))
            except TypeError:  # 旧式注入 store
                svc.secret_store.set(
                    svc.credential_ref(account["account_id"]), bundle_raw)
            svc.mark_credential_present(account["account_id"])
        except Exception:
            # 建号后落凭证失败：回滚 provider，不留无凭证半成品。
            svc.delete_provider(provider["provider_id"])
            raise
    except _oauth.OAuthError as exc:
        raise HTTPException(status_code=400,
                            detail={"error": {"code": exc.code, "message": str(exc)}})
    except ModelHubError as exc:
        raise _err(exc)
    finally:
        svc.secret_store.delete(staging_name)
    # 拿到 token ≠ API 已验证可用：status 保持 not_connected，
    # 以发现/测试的真实结果为准，不假装已连接。
    return {"provider": svc.get_provider(provider["provider_id"]),
            "token": {k: v for k, v in result.items() if k != "secret_name"}}


@router.post("/api/v2/model-hub/oauth/oidc-discover")
def oauth_oidc_discover(body: OidcDiscover, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        return _oauth.discover_oidc_config(body.issuer_url)
    except _oauth.OAuthError as exc:
        raise HTTPException(status_code=400,
                            detail={"error": {"code": exc.code, "message": str(exc)}})


@router.post("/api/v2/model-hub/providers/{provider_id}/oauth/refresh")
def oauth_refresh(provider_id: str, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    """显式刷新订阅 token；失败诚实报错，invalid_grant 类标记 failed。"""
    require_owner_admin(context)
    require_existing_space(space_id)
    svc = get_service()
    try:
        # ?space_id= 时他 Space 订阅中性 404，不可刷新不可见
        provider = svc.get_provider(provider_id, space_id=space_id)
    except ModelHubError as exc:
        raise _err(exc)
    if provider["auth_kind"] != "subscription_oauth":
        raise HTTPException(status_code=400, detail={"error": {
            "code": "not_oauth_provider",
            "message": "该供应商不是订阅 OAuth 连接，无需刷新。"}})
    accounts = [a for a in provider["accounts"] if a["credential"]["present"]]
    if not accounts:
        raise HTTPException(status_code=400, detail={"error": {
            "code": "no_credential", "message": "该订阅连接没有凭证，请重新授权。"}})
    account = accounts[0]
    try:
        config = _oauth.config_from_stored(provider.get("oauth_config"))
        # secret-space-ui 收敛：省略 ?space_id= 时按账号归属刷新，
        # 不不限域读 token 束；回读 provider 同口径。
        eff = space_id if space_id is not None else (
            (account.get("ownership") or {}).get("space_id") or "")
        result = _oauth.refresh_token(
            custom=config, secret_store=svc.secret_store,
            secret_name=svc.credential_ref(account["account_id"]),
            space_id=eff)
    except _oauth.OAuthError as exc:
        if exc.code == "token_exchange_failed":
            svc.set_provider_status(provider_id, "failed",
                                    error={"code": exc.code, "message": exc.message})
        raise HTTPException(status_code=400,
                            detail={"error": {"code": exc.code, "message": exc.message}})
    return {"ok": True,
            "token": {k: v for k, v in result.items() if k != "secret_name"},
            "provider": svc.get_provider(provider_id, space_id=eff)}


@router.get("/api/v2/model-hub/providers")
def list_providers(space_id: Optional[str] = Query(default=None, max_length=200),
                   context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    require_existing_space(space_id)
    return {"providers": get_service().list_providers(space_id=space_id)}


@router.post("/api/v2/model-hub/providers", status_code=201)
def create_provider(body: ProviderCreate, context: AccountContext = Depends(require_account_principal), idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key")) -> Dict[str, Any]:
    """建 Provider（Idempotency-Key 同键同体只建一个；密钥指纹只入 sha256）。"""
    require_owner_admin(context)

    def _do():
        try:
            return get_service().create_provider(**body.model_dump())
        except ModelHubError as exc:
            raise _err(exc)
    return idempotent_response(
        context.principal, idempotency_key, "POST",
        "/api/v2/model-hub/providers", body.model_dump(), 201, _do)


@router.get("/api/v2/model-hub/providers/{provider_id}")
def get_provider(provider_id: str,
                 space_id: Optional[str] = Query(default=None, max_length=200),
                 context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    require_existing_space(space_id)
    try:
        return get_service().get_provider(provider_id, space_id=space_id)
    except ModelHubError as exc:
        raise _err(exc)


@router.patch("/api/v2/model-hub/providers/{provider_id}")
def patch_provider(provider_id: str, body: ProviderPatch, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    require_existing_space(space_id)
    svc = get_service()
    # 写面 Space 门控前置：跨 Space 中性 404，字段/status/凭证零落库。
    try:
        svc.get_provider(provider_id, space_id=space_id)
    except ModelHubError as exc:
        raise _err(exc)
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    api_key = data.pop("api_key", None)
    status = data.pop("status", None)
    if status is not None and status not in ("disabled", "not_connected"):
        # connected/testing/failed 只能由真实连接测试置位，PATCH
        # 手动设置一律拒绝且零落库（字段一并不动）。
        raise HTTPException(status_code=400, detail={"error": {
            "code": "connected_requires_verification",
            "message": "已连接只能由真实连接测试成功置位，不能手动"
                       "设置；手动只能停用或回到未验证。"}})
    ownership_fields = {k: data.pop(k) for k in
                        ("space_id", "company_id", "agent_id") if k in data}
    if ownership_fields:
        # 归属校验前置：Space 不存在/配对不一致时 provider 字段与
        # status 一并零落库，不许先改名再发现假绑定。
        _validate_ownership_fields(
            ownership_fields.get("space_id"),
            ownership_fields.get("company_id"),
            ownership_fields.get("agent_id"))
    try:
        was_connected = svc.get_provider(provider_id)["status"] == "connected"
        if data:
            svc.update_provider(provider_id, data, space_id=space_id)
        if api_key or ownership_fields:
            # Space 作用域内只动可见账号，绝不覆盖其他 Space 账号凭证。
            accounts = svc.list_accounts(provider_id, space_id=space_id)
            if api_key:
                svc.set_credential(accounts[0]["account_id"], api_key,
                                   **ownership_fields)
            else:
                svc.set_account_ownership(accounts[0]["account_id"],
                                          **ownership_fields)
        if status:
            svc.set_provider_status(provider_id, status)
        result = svc.get_provider(provider_id)
        if was_connected and result["status"] != "connected":
            # 停用/回未验证/换 Key 改配置失效：绑定员工模型断连。
            _notify_provider_connection(svc, provider_id, False)
        return result
    except ModelHubError as exc:
        raise _err(exc)


@router.delete("/api/v2/model-hub/providers/{provider_id}")
def delete_provider(provider_id: str, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    require_existing_space(space_id)
    svc = get_service()
    bound = _provider_bound_agents(svc, provider_id)
    try:
        result = svc.delete_provider(provider_id, space_id=space_id)
    except ModelHubError as exc:
        raise _err(exc)
    _apply_provider_connection(bound, False)
    return result


@router.post("/api/v2/model-hub/providers/{provider_id}/accounts", status_code=201)
def create_account(provider_id: str, body: AccountCreate, context: AccountContext = Depends(require_account_principal), idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key")) -> Dict[str, Any]:
    """建 Provider 账号（Idempotency-Key 同键同体只建一个；密钥指纹只入 sha256）。"""
    require_owner_admin(context)

    def _do():
        try:
            return get_service().create_account(
                provider_id, body.label, api_key=body.api_key,
                space_id=body.space_id, company_id=body.company_id,
                agent_id=body.agent_id)
        except ModelHubError as exc:
            raise _err(exc)
    return idempotent_response(
        context.principal, idempotency_key, "POST",
        f"/api/v2/model-hub/providers/{provider_id}/accounts",
        body.model_dump(), 201, _do)


def _credential_for(svc: ModelHubService, provider: Dict[str, Any],
                    space_id: Optional[str] = None):
    """(bearer 凭证, error)：订阅 OAuth 取 access_token 并按需刷新；
    过期无 refresh 等诚实错误结构化返回，不发过期 token 假装测试。"""
    for account in provider["accounts"]:
        if account["credential"]["present"]:
            try:
                return svc.fetch_bearer_credential(
                    provider["provider_id"], account["account_id"],
                    space_id=space_id), None
            except _oauth.OAuthError as exc:
                return None, {"code": exc.code, "message": exc.message}
    return None, None


@router.post("/api/v2/model-hub/providers/{provider_id}/test-connection")
def test_connection(provider_id: str, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    require_existing_space(space_id)
    svc = get_service()
    try:
        provider = svc.get_provider(provider_id, space_id=space_id)
    except ModelHubError as exc:
        raise _err(exc)
    if provider["is_mock"]:
        return {"ok": True, "is_mock": True, "discovery_supported": False,
                "model_count": 0, "error": None,
                "note": "Mock 供应商：不代表真实连接。"}
    credential, cred_error = _credential_for(svc, provider, space_id=space_id)
    if cred_error is not None:
        svc.set_provider_status(provider_id, "failed", error=cred_error)
        _notify_provider_connection(svc, provider_id, False)
        return {"ok": False, "discovery_supported": True,
                "model_count": 0, "error": cred_error}
    svc.set_provider_status(provider_id, "testing")
    result = _discovery.test_connection(
        protocol=provider["protocol"], base_url=provider["base_url"] or "",
        api_key=credential,
        provider_type=provider["adapter_type"])
    svc.set_provider_status(provider_id, "connected" if result["ok"] else "failed",
                            error=result["error"],
                            verified=bool(result["ok"]))
    _notify_provider_connection(svc, provider_id, bool(result["ok"]))
    return result


@router.post("/api/v2/model-hub/providers/{provider_id}/discover-models")
def discover(provider_id: str, persist: bool = True, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    require_existing_space(space_id)
    svc = get_service()
    try:
        provider = svc.get_provider(provider_id, space_id=space_id)
    except ModelHubError as exc:
        raise _err(exc)
    credential, cred_error = _credential_for(svc, provider, space_id=space_id)
    if cred_error is not None:
        if not provider["is_mock"] and provider["status"] != "disabled":
            svc.set_provider_status(provider_id, "failed", error=cred_error)
            _notify_provider_connection(svc, provider_id, False)
        return {"discovery_supported": True, "models": [],
                "error": cred_error, "persisted": []}
    result = _discovery.discover_models(
        protocol=provider["protocol"], base_url=provider["base_url"] or "",
        api_key=credential,
        provider_type=provider["adapter_type"])
    # W3: 发现是带凭证的真实请求，成功即已连接（此前卡片在发现成功
    # 后仍显示「未连接」，与事实不符）；不支持发现不改状态。
    if not provider["is_mock"] and provider["status"] != "disabled":
        if result["error"] is None:
            # 带凭证的真实上游请求成功，即验证证据。
            svc.set_provider_status(provider_id, "connected", verified=True)
            _notify_provider_connection(svc, provider_id, True)
        elif result.get("discovery_supported"):
            svc.set_provider_status(provider_id, "failed",
                                    error=result["error"])
            _notify_provider_connection(svc, provider_id, False)
    created = []
    if persist and result["error"] is None:
        source = ("subscription" if provider["auth_kind"] == "subscription_oauth"
                  else "discovered")
        for m in result["models"]:
            try:
                created.append(svc.create_model(
                    provider_id, m["upstream_model_id"],
                    display_name=m.get("display_name"),
                    capabilities=m.get("capabilities"),
                    capability_source=m.get("capability_source", "unknown"),
                    context_length=m.get("context_length"), source=source))
            except ModelHubError:
                pass  # 已存在则跳过（幂等发现）
    return {**result, "persisted": created}


@router.get("/api/v2/model-hub/providers/{provider_id}/models")
def list_provider_models(provider_id: str, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    require_existing_space(space_id)
    return {"models": get_service().list_models(
        provider_id=provider_id, space_id=space_id)}


@router.post("/api/v2/model-hub/providers/{provider_id}/models", status_code=201)
def create_model(provider_id: str, body: ModelCreate, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal), idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key")) -> Dict[str, Any]:
    """建模型（Idempotency-Key 同键同体只建一个，回放原模型）。"""
    require_owner_admin(context)
    require_existing_space(space_id)

    def _do():
        try:
            return get_service().create_model(
                provider_id, space_id=space_id, **body.model_dump())
        except ModelHubError as exc:
            raise _err(exc)
    return idempotent_response(
        context.principal, idempotency_key, "POST",
        f"/api/v2/model-hub/providers/{provider_id}/models",
        body.model_dump(), 201, _do)


@router.patch("/api/v2/model-hub/models/{model_pk}")
def patch_model(model_pk: str, body: ModelPatch, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    require_existing_space(space_id)
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    try:
        return get_service().update_model(model_pk, data, space_id=space_id)
    except ModelHubError as exc:
        raise _err(exc)


@router.delete("/api/v2/model-hub/models/{model_pk}")
def delete_model(model_pk: str, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    require_existing_space(space_id)
    try:
        return get_service().delete_model(model_pk, space_id=space_id)
    except ModelHubError as exc:
        raise _err(exc)


@router.get("/api/v2/model-hub/models")
def list_models(capability: Optional[str] = None,
                q: Optional[str] = None, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    require_existing_space(space_id)
    return {"models": get_service().list_models(
        capability=capability, q=q, space_id=space_id)}


@router.get("/api/v2/model-hub/global-default")
def get_global_default(context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    return get_service().get_global_default()


@router.put("/api/v2/model-hub/global-default")
def put_global_default(body: GlobalDefaultPut, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    require_existing_space(space_id)
    # 换模型门：黄金回归 blocked 时拒绝切换（无基线未验放行登记）。
    enforce_golden_gate("换全局默认模型")
    fallback = (body.fallback_model_pk
                if "fallback_model_pk" in body.model_fields_set else ...)
    try:
        return get_service().set_global_default(
            body.model_pk, fallback_model_pk=fallback, space_id=space_id)
    except ModelHubError as exc:
        raise _err(exc)


@router.post("/api/v2/model-hub/discover-preview")
def discover_preview(body: DiscoverPreview, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    """填 Key/Base URL 先真拉模型列表再决定保存：不建 provider、
    不存 Key、不持久化模型；失败返回真错误，UI 仍可手动填 Model ID。
    SSRF/协议适配与正式发现同一路径（discovery.discover_models）。"""
    require_owner_admin(context)
    from src.common import preview_value as _pv

    adapter_type = _pv.label_or_empty(
        getattr(body, "adapter_type", None), 128) or "openai_compatible"
    default_protocol, default_base = provider_defaults(adapter_type)
    protocol = _pv.label_or_empty(
        getattr(body, "protocol", None), 128) or default_protocol
    raw_base = getattr(body, "base_url", None)
    if isinstance(raw_base, str) and raw_base.strip():
        base_url = _pv.safe_base_url_echo(raw_base) or ""
    elif raw_base is None or (isinstance(raw_base, str)
                              and not raw_base.strip()):
        base_url = _pv.safe_base_url_echo(default_base) or ""
    else:
        base_url = ""
    key_value = _pv.secret_input_or_empty(
        getattr(body, "api_key", None), 4096)
    result = _discovery.discover_models(
        protocol=protocol, base_url=base_url, api_key=key_value,
        provider_type=adapter_type)
    if not isinstance(result, dict):
        result = {
            "discovery_supported": False,
            "models": [],
            "error": {
                "code": "invalid_discovery_result",
                "message": "模型发现返回不合法，请手动填写模型 ID。",
            },
        }
    return {**result, "protocol": protocol, "base_url": base_url or None,
            "persisted": []}


def _space_bot_ids(context, space_id):
    """realfix2-B Space 员工集合 + fullaudit-F3 归属校验（他人 Space 404）。"""
    return space_bot_ids_owned(context, space_id)


@router.get("/api/v2/model-bindings")
def list_bindings(space_id: Optional[str] = Query(default=None, max_length=128),
                  context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    """员工模型绑定列表；?space_id= 只留该 Space 员工的绑定。
    Provider/模型目录本身是全局实体，不按 Space 过滤。成员仅自己员工。"""
    bot_ids = _space_bot_ids(context, space_id)
    own = own_bot_ids(context)
    if own is not None:
        bot_ids = own if bot_ids is None else (bot_ids & own)
    bindings = get_service().list_bindings(bot_ids)
    return {"bindings": bindings, "count": len(bindings), "space_id": space_id}


@router.get("/api/v2/agents/{agent_id}/model-binding")
def get_binding(agent_id: str,
                space_id: Optional[str] = Query(default=None, max_length=128),
                context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_agent_read(context, agent_id, space_id)
    return {"binding": get_service().get_binding(agent_id)}


@router.put("/api/v2/agents/{agent_id}/model-binding")
def put_binding(agent_id: str, body: BindingPut,
                space_id: Optional[str] = Query(default=None, max_length=128),
                context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_agent_admin(context, agent_id, space_id)
    enforce_golden_gate("换员工模型绑定")
    try:
        return get_service().set_binding(
            agent_id, space_id=space_id, **body.model_dump())
    except ModelHubError as exc:
        raise _err(exc)


@router.get("/api/v2/agents/{agent_id}/model-resolve")
def resolve(agent_id: str, task_type: Optional[str] = None,
            space_id: Optional[str] = Query(default=None, max_length=128),
            context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    """无模型配置是正常空状态（新装/未连接模型），返回 200 空结果，
    不让页面每次打开员工详情都在 console 里报 400；绑定失效（模型被删/
    停用/缺凭证）仍是真错误，保留 400。service.resolve 语义不变
    （runtime.provider_for_agent 靠 BindingInvalidError 判无模型）。
    fullaudit-F3：成员仅可解析自己员工，带 Space 上下文须同 Space。"""
    require_agent_read(context, agent_id, space_id)
    try:
        resolved = get_service().resolve(agent_id, task_type=task_type)
        resolved["resolved"] = True
        return resolved
    except BindingInvalidError as exc:
        if exc.code == "no_model_configured":
            return {"resolved": False, "agent_id": agent_id,
                    "task_type": task_type, "model_pk": None,
                    "code": exc.code, "message": exc.message}
        raise _err(exc)
    except ModelHubError as exc:
        raise _err(exc)


# --------------------------------------------------------------------- #
# 本地模型权重管理（全球融合29分片B）：权重目录登记/续传/校验/删除/
# 清理 + 登记为 model_hub 本地 provider 可选。管理面仅根账号
# （require_owner_admin），带 ?space_id=/body space_id 时 Space 必须
# 真实存在（require_existing_space），跨 Space 权重不可见（404）。
# --------------------------------------------------------------------- #
_weights_manager = None


def get_weights_manager():
    global _weights_manager
    with _lock:
        if _weights_manager is None:
            from ..model_hub.weights import LocalWeightsManager
            _weights_manager = LocalWeightsManager()
        return _weights_manager


def _weights_err(exc) -> HTTPException:
    status = 404 if exc.code == "weight_not_found" else 400
    return HTTPException(status_code=status, detail=exc.to_envelope())


class WeightsRegister(BaseModel):
    path: str
    space_id: Optional[str] = None


class WeightsDownload(BaseModel):
    url: str
    filename: str
    expected_sha256: Optional[str] = None
    expected_size: Optional[int] = None
    space_id: Optional[str] = None


class WeightsSpace(BaseModel):
    space_id: Optional[str] = None


class WeightsRegisterProvider(BaseModel):
    weight_id: Optional[str] = None
    space_id: Optional[str] = None


def _weights_gate(context, space_id):
    require_owner_admin(context)
    require_existing_space(space_id)


@router.get("/api/v2/model-hub/local-weights")
def list_local_weights(space_id: Optional[str] = Query(default=None, max_length=200),
                       context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    _weights_gate(context, space_id)
    mgr = get_weights_manager()
    return {"weights": mgr.list(space_id), "summary": mgr.summary(space_id)}


@router.post("/api/v2/model-hub/local-weights/scan")
def scan_local_weights(body: WeightsSpace,
                       context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    _weights_gate(context, body.space_id)
    return get_weights_manager().scan(body.space_id)


@router.post("/api/v2/model-hub/local-weights/register", status_code=201)
def register_local_weight(body: WeightsRegister,
                          context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    from ..model_hub.weights import WeightsError
    _weights_gate(context, body.space_id)
    try:
        return get_weights_manager().register_local(body.path, body.space_id)
    except WeightsError as exc:
        raise _weights_err(exc)


@router.post("/api/v2/model-hub/local-weights/download", status_code=201)
def download_local_weight(body: WeightsDownload,
                          context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    from ..model_hub.weights import WeightsError
    _weights_gate(context, body.space_id)
    try:
        return get_weights_manager().download(
            body.url, body.filename,
            expected_sha256=body.expected_sha256,
            expected_size=body.expected_size, space_id=body.space_id)
    except WeightsError as exc:
        raise _weights_err(exc)


@router.post("/api/v2/model-hub/local-weights/cleanup")
def cleanup_local_weights(body: WeightsSpace,
                          context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    _weights_gate(context, body.space_id)
    return get_weights_manager().cleanup(body.space_id)


@router.post("/api/v2/model-hub/local-weights/register-provider")
def register_local_weights_provider(body: WeightsRegisterProvider,
                                    context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    from ..model_hub.weights import WeightsError
    _weights_gate(context, body.space_id)
    try:
        return get_weights_manager().register_provider(
            get_service(), weight_id=body.weight_id, space_id=body.space_id)
    except WeightsError as exc:
        raise _weights_err(exc)
    except ModelHubError as exc:
        raise _err(exc)


@router.post("/api/v2/model-hub/local-weights/{weight_id}/verify")
def verify_local_weight(weight_id: str,
                        space_id: Optional[str] = Query(default=None, max_length=200),
                        context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    from ..model_hub.weights import WeightsError
    _weights_gate(context, space_id)
    try:
        return get_weights_manager().verify(weight_id, space_id)
    except WeightsError as exc:
        raise _weights_err(exc)


@router.delete("/api/v2/model-hub/local-weights/{weight_id}")
def delete_local_weight(weight_id: str,
                        space_id: Optional[str] = Query(default=None, max_length=200),
                        context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    from ..model_hub.weights import WeightsError
    _weights_gate(context, space_id)
    try:
        return get_weights_manager().delete(weight_id, space_id)
    except WeightsError as exc:
        raise _weights_err(exc)
