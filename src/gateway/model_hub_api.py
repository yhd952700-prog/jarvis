"""Model Hub 真实后端 API（D 线第 2 步）。

端点见 D 线契约 SPEC §2.2，另加订阅预设/授权与 resolve。
凭证 write-only：api_key/token 只进 SecretStore，响应永不回显。
挂载时在 main.py 套 _require_human；fullaudit-F3 起端点内再加账号门控：
Provider/模型/global-default 管理面仅根账号（含零账号本地会话），成员
仅可读自己员工的绑定；带 ?space_id= 时员工不在该 Space 一律 404。
"""

from __future__ import annotations

import threading
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..model_hub import discovery as _discovery
from ..model_hub import oauth as _oauth
from ..model_hub.service import BindingInvalidError, ModelHubError, ModelHubService
from .account_context import AccountContext, require_account_principal
from .space_guard import (own_bot_ids, require_agent_admin,
                          require_agent_read, require_owner_admin,
                          space_bot_ids_owned)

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
    return HTTPException(status_code=status, detail=exc.to_envelope())


class ProviderCreate(BaseModel):
    display_name: str
    adapter_type: str
    protocol: str = "openai_chat"
    base_url: Optional[str] = None
    auth_kind: str = "api_key"
    is_mock: bool = False
    oauth_config: Optional[Dict[str, Any]] = None
    api_key: Optional[str] = None  # write-only
    account_label: Optional[str] = None


class ProviderPatch(BaseModel):
    display_name: Optional[str] = None
    base_url: Optional[str] = None
    protocol: Optional[str] = None
    oauth_config: Optional[Dict[str, Any]] = None
    api_key: Optional[str] = None  # write-only，更新默认账号凭证
    status: Optional[str] = None


class AccountCreate(BaseModel):
    label: str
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


class OAuthCallback(BaseModel):
    code: str
    state: str
    preset_id: Optional[str] = None
    custom: Optional[Dict[str, Any]] = None
    client_id: Optional[str] = None
    redirect_uri: str = ""
    display_name: Optional[str] = None
    base_url: Optional[str] = None
    protocol: str = "openai_chat"


# OAuth 进行中状态（state -> code_verifier），仅内存、短时、用后即删
_pending_oauth: Dict[str, str] = {}


def _custom_cfg(raw: Optional[Dict[str, Any]]):
    if not raw:
        return None
    return _oauth.CustomOAuthConfig(
        name=str(raw.get("name") or ""),
        authorization_url=str(raw.get("authorization_url") or ""),
        token_url=str(raw.get("token_url") or ""),
        client_id=str(raw.get("client_id") or ""),
        scopes=list(raw.get("scopes") or []),
        redirect_uri=str(raw.get("redirect_uri") or ""),
    )


@router.get("/api/v2/model-hub/subscription-presets")
def subscription_presets(context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    return {"presets": _oauth.list_subscription_presets(),
            "custom_oauth_supported": True}


@router.post("/api/v2/model-hub/oauth/start")
def oauth_start(body: OAuthStart, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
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
    _pending_oauth[state] = verifier
    return {"authorization_url": url, "state": state}


@router.post("/api/v2/model-hub/oauth/callback")
def oauth_callback(body: OAuthCallback, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    verifier = _pending_oauth.pop(body.state, None)
    if not verifier:
        raise HTTPException(status_code=400, detail={"error": {
            "code": "invalid_state", "message": "授权状态无效或已过期，请重新发起。"}})
    svc = get_service()
    preset = body.preset_id or "custom"
    name = body.display_name or (body.custom or {}).get("name") or preset
    try:
        provider = svc.create_provider(
            display_name=name, adapter_type=preset, protocol=body.protocol,
            base_url=body.base_url, auth_kind="subscription_oauth",
            oauth_config={"preset_id": body.preset_id, "custom": body.custom,
                          "client_id": body.client_id,
                          "redirect_uri": body.redirect_uri})
        account = provider["accounts"][0]
        secret_name = svc.credential_ref(account["account_id"])
        result = _oauth.exchange_code(
            preset_id=body.preset_id, custom=_custom_cfg(body.custom),
            client_id=body.client_id, redirect_uri=body.redirect_uri,
            code=body.code, code_verifier=verifier,
            secret_store=svc.secret_store, secret_name=secret_name)
        svc.mark_credential_present(account["account_id"])
    except _oauth.OAuthError as exc:
        raise HTTPException(status_code=400,
                            detail={"error": {"code": exc.code, "message": str(exc)}})
    except ModelHubError as exc:
        raise _err(exc)
    return {"provider": svc.get_provider(provider["provider_id"]),
            "token": result}


@router.get("/api/v2/model-hub/providers")
def list_providers(context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    return {"providers": get_service().list_providers()}


@router.post("/api/v2/model-hub/providers", status_code=201)
def create_provider(body: ProviderCreate, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        return get_service().create_provider(**body.model_dump())
    except ModelHubError as exc:
        raise _err(exc)


@router.get("/api/v2/model-hub/providers/{provider_id}")
def get_provider(provider_id: str, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        return get_service().get_provider(provider_id)
    except ModelHubError as exc:
        raise _err(exc)


@router.patch("/api/v2/model-hub/providers/{provider_id}")
def patch_provider(provider_id: str, body: ProviderPatch, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    svc = get_service()
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    api_key = data.pop("api_key", None)
    status = data.pop("status", None)
    try:
        if data:
            svc.update_provider(provider_id, data)
        if api_key:
            accounts = svc.list_accounts(provider_id)
            svc.set_credential(accounts[0]["account_id"], api_key)
        if status:
            svc.set_provider_status(provider_id, status)
        return svc.get_provider(provider_id)
    except ModelHubError as exc:
        raise _err(exc)


@router.delete("/api/v2/model-hub/providers/{provider_id}")
def delete_provider(provider_id: str, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        return get_service().delete_provider(provider_id)
    except ModelHubError as exc:
        raise _err(exc)


@router.post("/api/v2/model-hub/providers/{provider_id}/accounts", status_code=201)
def create_account(provider_id: str, body: AccountCreate, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        return get_service().create_account(provider_id, body.label,
                                            api_key=body.api_key)
    except ModelHubError as exc:
        raise _err(exc)


def _credential_for(svc: ModelHubService, provider: Dict[str, Any]) -> Optional[str]:
    for account in provider["accounts"]:
        if account["credential"]["present"]:
            return svc.fetch_credential(account["account_id"])
    return None


@router.post("/api/v2/model-hub/providers/{provider_id}/test-connection")
def test_connection(provider_id: str, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    svc = get_service()
    try:
        provider = svc.get_provider(provider_id)
    except ModelHubError as exc:
        raise _err(exc)
    if provider["is_mock"]:
        return {"ok": True, "is_mock": True, "discovery_supported": False,
                "model_count": 0, "error": None,
                "note": "Mock 供应商：不代表真实连接。"}
    svc.set_provider_status(provider_id, "testing")
    result = _discovery.test_connection(
        protocol=provider["protocol"], base_url=provider["base_url"] or "",
        api_key=_credential_for(svc, provider),
        provider_type=provider["adapter_type"])
    svc.set_provider_status(provider_id, "connected" if result["ok"] else "failed",
                            error=result["error"])
    return result


@router.post("/api/v2/model-hub/providers/{provider_id}/discover-models")
def discover(provider_id: str, persist: bool = True, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    svc = get_service()
    try:
        provider = svc.get_provider(provider_id)
    except ModelHubError as exc:
        raise _err(exc)
    result = _discovery.discover_models(
        protocol=provider["protocol"], base_url=provider["base_url"] or "",
        api_key=_credential_for(svc, provider),
        provider_type=provider["adapter_type"])
    # W3: 发现是带凭证的真实请求，成功即已连接（此前卡片在发现成功
    # 后仍显示「未连接」，与事实不符）；不支持发现不改状态。
    if not provider["is_mock"] and provider["status"] != "disabled":
        if result["error"] is None:
            svc.set_provider_status(provider_id, "connected")
        elif result.get("discovery_supported"):
            svc.set_provider_status(provider_id, "failed",
                                    error=result["error"])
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
def list_provider_models(provider_id: str, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    return {"models": get_service().list_models(provider_id=provider_id)}


@router.post("/api/v2/model-hub/providers/{provider_id}/models", status_code=201)
def create_model(provider_id: str, body: ModelCreate, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        return get_service().create_model(provider_id, **body.model_dump())
    except ModelHubError as exc:
        raise _err(exc)


@router.patch("/api/v2/model-hub/models/{model_pk}")
def patch_model(model_pk: str, body: ModelPatch, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    try:
        return get_service().update_model(model_pk, data)
    except ModelHubError as exc:
        raise _err(exc)


@router.delete("/api/v2/model-hub/models/{model_pk}")
def delete_model(model_pk: str, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        return get_service().delete_model(model_pk)
    except ModelHubError as exc:
        raise _err(exc)


@router.get("/api/v2/model-hub/models")
def list_models(capability: Optional[str] = None,
                q: Optional[str] = None, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    return {"models": get_service().list_models(capability=capability, q=q)}


@router.get("/api/v2/model-hub/global-default")
def get_global_default(context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    return get_service().get_global_default()


@router.put("/api/v2/model-hub/global-default")
def put_global_default(body: GlobalDefaultPut, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        return get_service().set_global_default(body.model_pk)
    except ModelHubError as exc:
        raise _err(exc)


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
    try:
        return get_service().set_binding(agent_id, **body.model_dump())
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
