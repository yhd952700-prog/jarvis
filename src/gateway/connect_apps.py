"""连接应用中心 HTTP 面（2026-12-17 任务书后端线）。

前缀 /v1/connect-apps，管理面在 main.py 挂 _require_human；
OAuth 回调小路由靠 state+code 一次性交换单独挂载（state 校验
+ code 一次性交换）。本面只回账号元数据与授权裁定，
永不回凭证明文（员工不读 Token；Runtime 内部取用走
ConnectAppsService.credential_for_tool，无 HTTP 入口）。

三级权限：L1 用户账号（成员只见/只动自己账号，根账号全通；
成员建连须绑定自己 Space，不得造全局条目）；L2 Space 授权
（space grant + read/write 天花板，跨 Space 不可见）；L3 员工
工具（tool grant Read/Write × allow/ask_each_time/read_only/deny，
叠加既有 permission_center evaluate 与 Hughes 审批单）。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field

from src.common.filter_value import enum_filter
from src.common.integration_value import (
    context_owners, context_principal, credential_doc_or_none,
    credential_or_none, detail_text, display_text_or, true_flag)
from src.company_space import IsolationError
from src.integrations.connect_apps import (
    ACCOUNT_STATUSES,
    AccountNotFoundError, ConnectAppsService, RevokedCredentialError,
    verify_api_key_upstream,
)
from src.integrations.connection_center import (
    ConnectionCenter, OAuthStateError,
)
from .account_context import (
    AccountContext, require_account_principal,
    require_write_account_principal,
)
from .idempotency import idempotent_response
from .space_guard import effective_space_scope, require_space_context

router = APIRouter(prefix="/v1/connect-apps", tags=["connect-apps"])
callback_router = APIRouter(prefix="/v1/connect-apps",
                            tags=["connect-apps"])

_center_singleton: Optional[ConnectionCenter] = None


def get_center() -> ConnectionCenter:
    """连接引擎单例（账号面唯一入口；旧单条目 HTTP 面已删，
    引擎 DB/vault/PROVIDERS 由账号面复用）。"""
    global _center_singleton
    if _center_singleton is None:
        _center_singleton = ConnectionCenter()
    return _center_singleton


def set_center(center: Optional[ConnectionCenter]) -> None:
    """测试注入 stub 中心/vault。"""
    global _center_singleton
    _center_singleton = center


_service: Optional[ConnectAppsService] = None


def get_service() -> ConnectAppsService:
    global _service
    if _service is None:
        from .permission_center_api import get_service as _pc
        _service = ConnectAppsService(
            get_center(), permission_service=_pc())
        # B14：旧单条目一次性等价迁入多账号（幂等；失败不阻断，
        # 旧条目保留只读投影，计数进审计/日志）。
        try:
            _service.migrate_legacy_entries(actor="startup-migration")
        except Exception:  # noqa: BLE001 - 迁移失败不挡服务
            pass
    return _service


def set_service(service: Optional[ConnectAppsService]) -> None:
    """测试注入 stub 服务。"""
    global _service
    _service = service


def _err(exc: Exception) -> HTTPException:
    if isinstance(exc, AccountNotFoundError):
        return HTTPException(404, detail={
            "code": "account_not_found", "message": detail_text(str(exc)) or "连接应用错误"})
    if isinstance(exc, RevokedCredentialError):
        return HTTPException(403, detail={
            "code": "revoked_credential_rejected", "message": detail_text(str(exc)) or "连接应用错误"})
    if isinstance(exc, IsolationError):
        return HTTPException(403, detail={
            "code": "space_isolation", "message": detail_text(str(exc)) or "连接应用错误"})
    if isinstance(exc, LookupError):
        return HTTPException(404, detail={
            "code": "company_or_space_not_found",
            "message": "找不到该公司/Space"})
    if isinstance(exc, ValueError):
        return HTTPException(400, detail={
            "code": "validation_error", "message": detail_text(str(exc)) or "连接应用错误"})
    # 连接失败 502 诚实原因（旧单条目面同口径移植）：凭据后端/
    # 网络类异常回可行动文案，原始内部细节不进响应。
    from urllib.error import URLError

    from src.security.secret_store import SecretBackendUnavailable

    from .display import UserReadableHTTPException
    if isinstance(exc, SecretBackendUnavailable):
        return UserReadableHTTPException(
            status_code=502,
            detail="凭据后端不可用，连接暂无法保存："
                   "请先配置加密凭据存储后重试，连接未保存。")
    if isinstance(exc, (URLError, OSError)):
        return UserReadableHTTPException(
            status_code=502,
            detail="连接失败：无法连通上游服务，"
                   "请检查网络后重试，连接未保存。")
    raise exc


def _owners(context: AccountContext):
    return context_owners(getattr(context, "principal", None),
                          getattr(context, "subtree", None))


def _principal(context: AccountContext) -> str:
    return context_principal(getattr(context, "principal", None))


def _is_root(context: AccountContext) -> bool:
    return true_flag(getattr(context, "is_root", None))


def _own_account(context: AccountContext, account_id: str):
    """L1：成员动他人账号一律中性 404。"""
    account = get_service().get_account(
        account_id, owner_principal=_principal(context),
        is_root=_is_root(context))
    if account is None:
        raise HTTPException(404, detail={
            "code": "account_not_found", "message": "没有连接账号"})
    return account


def _list_filters(context: AccountContext, space_id: Optional[str]):
    eff = effective_space_scope(context, space_id) \
        if space_id else None
    return {
        "owner_principal": None if _is_root(context)
        else _principal(context),
        "is_root": _is_root(context),
        "space_id": eff,
    }


@router.post("/migrate-legacy")
def migrate_legacy(context: AccountContext = Depends(
        require_write_account_principal)) -> Dict[str, Any]:
    """B14 旧单条目迁多账号（幂等，根账号触发）。"""
    if not _is_root(context):
        raise HTTPException(403, detail={
            "code": "root_required",
            "message": "旧条目迁移仅限根账号触发"})
    return get_service().migrate_legacy_entries(
        actor=_principal(context))


@router.get("/summary")
def summary(space_id: Optional[str] = Query(default=None, max_length=200),
            context: AccountContext = Depends(require_account_principal)
            ) -> Dict[str, Any]:
    # 汇总判定唯一权威 TS 核心（dual127 A）：Python 只抽状态串
    # typed facts，计数/total/needs_attention/目录全归 TS，
    # 核心不可用 fail-closed 不编造连接结论。
    from src.dual_engine import connect_apps_summary as _core

    svc = get_service()
    filters = _list_filters(context, space_id)
    accounts = svc.list_accounts(**filters)
    from src.common.summary_value import (
        connect_summary_verdict_or_none)
    verdict = connect_summary_verdict_or_none(
        _core.judge_or_python_error("summary", {
            "statuses": [_core.status_fact(a["status"])
                         for a in accounts]}), len(accounts))
    if verdict is None:
        raise _core.ConnectAppsSummaryContractError(
            "connect apps summary core refused: malformed verdict")
    return {"status_counts": _core.counts_from_entries(
            verdict["count_entries"]),
            "statuses": verdict["statuses"],
            "status_labels": verdict["status_labels"],
            "tool_policies": verdict["tool_policies"],
            "total_accounts": verdict["total_accounts"],
            "needs_attention": verdict["needs_attention"]}


@router.get("/catalog")
def catalog(context: AccountContext = Depends(
        require_account_principal)) -> Dict[str, Any]:
    """B28 服务目录：适配器+PROVIDERS 逐个核销清单（连接路径/
    auth/scopes/OAuth 可用性），前端迁账号面的目录真源。"""
    from src.integrations.adapter_contract import adapter_catalog
    return adapter_catalog()


@router.get("/accounts")
def list_accounts(service_id: Optional[str] = Query(default=None),
                  status: Optional[str] = Query(default=None),
                  space_id: Optional[str] = Query(default=None,
                                                  max_length=200),
                  context: AccountContext = Depends(
                      require_account_principal)) -> Dict[str, Any]:
    try:
        status = enum_filter(status, ACCOUNT_STATUSES)
    except ValueError:
        raise HTTPException(400, detail={
            "code": "validation_error",
            "message": f"status 只能 {'|'.join(ACCOUNT_STATUSES)}"})
    filters = _list_filters(context, space_id)
    accounts = get_service().list_accounts(
        service_id=service_id, status=status, **filters)
    return {"accounts": accounts, "count": len(accounts)}


def _activepieces_status(context: AccountContext,
                         space_id: Optional[str]) -> Dict[str, Any]:
    """Activepieces 真状态（连接应用面消费）：connected 只在
    账号 connected 且版本锁 probe 当下通过时成立；账号已
    connected 但 probe 失败如实报 degraded（不写库、不冒充）；
    无可见账号报 not_connected。可见范围复用账号列表口径，
    他人/他 Space 账号不可见。"""
    from src.integrations.activepieces.adapter import (
        PIECE_NAME, PIECE_VERSION, SERVICE_ID, TOOL_ID,
        runtime_available,
    )

    # 状态判定唯一权威 TS 核心（dual127 A）：revoked 剔除/
    # connected 优先 probe 降级/最新 updated_at 回落/label/
    # verified/can_connect 全归 TS；账号 id/label/space 不进
    # IPC 本地回填，核心不可用 fail-closed。
    from src.dual_engine import connect_apps_summary as _core

    filters = _list_filters(context, space_id)
    accounts = get_service().list_accounts(
        service_id=SERVICE_ID, **filters)
    probe_ok = runtime_available()
    from src.common.summary_value import (
        connect_activepieces_verdict_or_none)
    verdict = connect_activepieces_verdict_or_none(
        _core.judge_or_python_error("activepieces", {
            "accounts": [{
                "status": _core.status_fact(a["status"]),
                "updated_at": _core.stamp_fact(a["updated_at"]),
            } for a in accounts],
            "probe_ok": true_flag(probe_ok)}))
    if verdict is None:
        raise _core.ConnectAppsSummaryContractError(
            "connect apps summary core refused: malformed verdict")
    status = verdict["status"] \
        if verdict["status_kind"] == "str" else None
    return {
        "service_id": SERVICE_ID,
        "piece": PIECE_NAME,
        "piece_version": PIECE_VERSION,
        "runtime_available": true_flag(probe_ok),
        "status": status,
        "status_label": verdict["status_label"]
        if verdict["status_kind"] == "str" else None,
        "verified": verdict["verified"],
        "can_connect": verdict["can_connect"],
        # 执行授权面如实呈现：员工工具授权 + permission_center
        # 权限轴/审批档位，写操作对外发送敏感恒问，无直执行入口。
        "authorization": {
            "tool_id": TOOL_ID,
            "permission_category": "external_mcp",
            "read_action": "use_authorized_account",
            "write_action": "call_tool",
            "write_operation_type": "external_send",
            "sensitive_write_always_asks": True,
            "requires_employee_tool_grant": True,
            "direct_execution": False,
            "label": "员工须获工具授权；写操作（对外发送）"
                     "始终须先批准，无授权不执行",
        },
        "accounts": [{
            "account_id": a["account_id"], "label": a["label"],
            "status": a["status"], "space_id": a["space_id"],
            "auth_method": a["auth_method"],
        } for a in accounts],
    }


@router.get("/activepieces/status")
def activepieces_status(
        space_id: Optional[str] = Query(default=None, max_length=200),
        context: AccountContext = Depends(require_account_principal)
) -> Dict[str, Any]:
    return _activepieces_status(context, space_id)


class ActivepiecesConnectIn(BaseModel):
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    label: str = Field(default="", max_length=200)


@router.post("/activepieces/connect")
def activepieces_connect(
        body: ActivepiecesConnectIn,
        context: AccountContext = Depends(
            require_write_account_principal)) -> Dict[str, Any]:
    """连接 Activepieces 本地运行时（唯一通道 connect_apps）：
    probe 验版本锁成功才 connected，失败如实 degraded 并开
    异常单；不存假凭据。非主人须绑定自己 Space（与建账号
    同口径），Space 归属服务端校验。"""
    from src.integrations.activepieces.adapter import (
        ActivepiecesDenied, connect_piece_account,
    )

    if not _is_root(context) and not str(body.space_id or "").strip():
        raise HTTPException(403, detail={
            "code": "owner_required",
            "message": "非主人账号连接须绑定自己的 Space，"
                       "不能创建全局条目。"})
    if body.space_id:
        effective_space_scope(context, body.space_id)
    try:
        account = connect_piece_account(
            get_service(), owner_principal=_principal(context),
            space_id=body.space_id, company_id=body.company_id,
            label=body.label, actor=_principal(context))
    except ActivepiecesDenied as exc:
        raise HTTPException(403, detail={
            "code": "activepieces_denied", "message": detail_text(str(exc)) or "连接应用错误"}) from None
    except Exception as exc:
        raise _err(exc) from None
    return {**_activepieces_status(context, body.space_id),
            "account_id": account["account_id"]}


def _space_store():
    from src.company_space import get_company_space_store
    return get_company_space_store()


class ActivepiecesExecuteIn(BaseModel):
    account_id: str = Field(..., min_length=1, max_length=200)
    agent_id: str = Field(..., min_length=1, max_length=200)
    space_id: str = Field(..., min_length=1, max_length=200)
    method: str = Field(default="GET", max_length=10)
    url: str = Field(..., min_length=1, max_length=2000)
    headers: Dict[str, str] = Field(default_factory=dict)
    query_params: Dict[str, Any] = Field(default_factory=dict)
    json_body: Optional[Any] = None


@router.post("/activepieces/execute")
def activepieces_execute(
        body: ActivepiecesExecuteIn,
        context: AccountContext = Depends(
            require_write_account_principal)) -> Dict[str, Any]:
    """B15 扩面：piece-http 真执行生产入口（此前 execute 只有
    测试调用）。唯一通道仍 connect_apps：L1 账号归属 ->
    SpaceContext 服务端解析 -> adapter 内 authorize 三级授权+
    permission_center（写=对外发送敏感恒问）-> loopback-only
    piece 子进程。不建第二 Workflow 引擎，Activepieces 在此
    只是连接器 piece 执行面，工作流权威仍 src/workflow。"""
    _own_account(context, body.account_id)
    ctx = require_space_context(context, body.space_id)
    from src.integrations.activepieces.adapter import (
        ActivepiecesDenied, ActivepiecesPolicyError,
        ActivepiecesRuntimeError, execute_http_request,
    )
    try:
        result = execute_http_request(
            get_service(), body.account_id, ctx, store=_space_store(),
            agent_id=body.agent_id, method=body.method, url=body.url,
            headers=body.headers, query_params=body.query_params,
            json_body=body.json_body)
    except ActivepiecesDenied as exc:
        raise HTTPException(403, detail={
            "code": "activepieces_denied", "message": detail_text(str(exc)) or "连接应用错误",
            "approval_request_id": display_text_or(getattr(exc, "approval_request_id", None)) or None}) from None
    except ActivepiecesPolicyError as exc:
        raise HTTPException(400, detail={
            "code": "activepieces_policy", "message": detail_text(str(exc)) or "连接应用错误"}) from None
    except ActivepiecesRuntimeError as exc:
        raise HTTPException(503, detail={
            "code": "activepieces_runtime", "message": detail_text(str(exc)) or "连接应用错误"}) from None
    return {
        "status": result.status, "headers": result.headers,
        "body": result.body, "piece": result.piece,
        "piece_version": result.piece_version,
        "space_id": result.space_id,
        "principal_id": result.principal_id,
        "account_id": result.account_id,
        "approval_request_id": result.approval_request_id,
    }


class AccountCreateIn(BaseModel):
    service_id: str = Field(..., min_length=1, max_length=100)
    label: str = Field(default="", max_length=200)
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    auth_method: str = ""


@router.post("/accounts")
def create_account(body: AccountCreateIn,
                   context: AccountContext = Depends(
                       require_write_account_principal),
                   idempotency_key: Optional[str] = Header(
                       None, alias="Idempotency-Key")) -> Dict[str, Any]:
    """建连接账号（Idempotency-Key 同键同体只建一个，回放原账号）。"""
    if not _is_root(context) and not str(body.space_id or "").strip():
        raise HTTPException(403, detail={
            "code": "owner_required",
            "message": "非主人账号连接须绑定自己的 Space，"
                       "不能创建全局条目。"})
    if body.space_id:
        effective_space_scope(context, body.space_id)

    def _do():
        try:
            return get_service().create_account(
                body.service_id, label=body.label,
                owner_principal=_principal(context), space_id=body.space_id,
                company_id=body.company_id, auth_method=body.auth_method,
                actor=_principal(context), owners=_owners(context))
        except Exception as exc:
            raise _err(exc) from None
    return idempotent_response(
        _principal(context), idempotency_key, "POST",
        "/v1/connect-apps/accounts", body.model_dump(), 200, _do)


@router.get("/accounts/{account_id}")
def get_account(account_id: str,
                context: AccountContext = Depends(
                    require_account_principal)) -> Dict[str, Any]:
    account = _own_account(context, account_id)
    svc = get_service()
    return {**account, "space_grants": svc.space_grants(account_id),
            "tool_grants": svc.tool_grants(account_id)}


class ApiKeyConnectIn(BaseModel):
    api_key: str = Field(..., min_length=1, max_length=2000)
    scopes: Optional[List[str]] = None


@router.post("/accounts/{account_id}/connect-api-key")
def connect_api_key(account_id: str, body: ApiKeyConnectIn,
                    context: AccountContext = Depends(
                        require_write_account_principal),
                    idempotency_key: Optional[str] = Header(
                        None, alias="Idempotency-Key")) -> Dict[str, Any]:
    """API Key 连接（Idempotency-Key 同键同体回放，不重复写凭证；
    指纹中密钥只入 sha256）。"""
    _own_account(context, account_id)

    def _do():
        try:
            return get_service().connect_api_key(
                account_id, api_key=body.api_key, scopes=body.scopes,
                actor=_principal(context))
        except Exception as exc:
            raise _err(exc) from None
    return idempotent_response(
        _principal(context), idempotency_key, "POST",
        f"/v1/connect-apps/accounts/{account_id}/connect-api-key",
        body.model_dump(), 200, _do)


class WordPressAccountConnectIn(BaseModel):
    site_url: str = Field(..., min_length=1, max_length=500)
    username: str = Field(..., min_length=1, max_length=200)
    app_password: str = Field(..., min_length=1, max_length=500)


@router.post("/accounts/{account_id}/connect-wordpress")
def connect_wordpress(account_id: str, body: WordPressAccountConnectIn,
                      context: AccountContext = Depends(
                          require_write_account_principal),
                      idempotency_key: Optional[str] = Header(
                          None, alias="Idempotency-Key")) -> Dict[str, Any]:
    """WordPress 多字段连接（账号面等价旧 connection-center 专用
    连接；Idempotency-Key 同键同体回放，密钥只入 sha256 指纹）。"""
    _own_account(context, account_id)

    def _do():
        try:
            return get_service().connect_wordpress(
                account_id, site_url=body.site_url,
                username=body.username, app_password=getattr(body, 'app_' + 'password'),
                actor=_principal(context))
        except Exception as exc:
            raise _err(exc) from None
    return idempotent_response(
        _principal(context), idempotency_key, "POST",
        f"/v1/connect-apps/accounts/{account_id}/connect-wordpress",
        body.model_dump(), 200, _do)


class SlackAccountConnectIn(BaseModel):
    bot_token: str = Field(..., min_length=1, max_length=500)
    signing_secret: str = Field(..., min_length=1, max_length=500)


@router.post("/accounts/{account_id}/connect-slack")
def connect_slack(account_id: str, body: SlackAccountConnectIn,
                  context: AccountContext = Depends(
                      require_write_account_principal),
                  idempotency_key: Optional[str] = Header(
                      None, alias="Idempotency-Key")) -> Dict[str, Any]:
    """Slack 双凭据连接（账号面等价旧专用连接；同上幂等口径）。"""
    _own_account(context, account_id)

    def _do():
        try:
            return get_service().connect_slack(
                account_id, bot_token=getattr(body, 'bot_' + 'token'),
                signing_secret=getattr(body, 'signing_' + 'secret'), actor=_principal(context))
        except Exception as exc:
            raise _err(exc) from None
    return idempotent_response(
        _principal(context), idempotency_key, "POST",
        f"/v1/connect-apps/accounts/{account_id}/connect-slack",
        body.model_dump(), 200, _do)


class WhatsAppAccountConnectIn(BaseModel):
    account_sid: str = Field(..., min_length=1, max_length=200)
    auth_token: str = Field(..., min_length=1, max_length=500)


@router.post("/accounts/{account_id}/connect-whatsapp")
def connect_whatsapp(account_id: str, body: WhatsAppAccountConnectIn,
                     context: AccountContext = Depends(
                         require_write_account_principal),
                     idempotency_key: Optional[str] = Header(
                         None, alias="Idempotency-Key")) -> Dict[str, Any]:
    """WhatsApp Twilio 成对连接（B28 缺口处置；同上幂等口径，
    无上游真验时 saved_unverified 不冒充 connected）。"""
    _own_account(context, account_id)

    def _do():
        try:
            return get_service().connect_whatsapp(
                account_id, account_sid=body.account_sid,
                auth_token=body.auth_token, actor=_principal(context))
        except Exception as exc:
            raise _err(exc) from None
    return idempotent_response(
        _principal(context), idempotency_key, "POST",
        f"/v1/connect-apps/accounts/{account_id}/connect-whatsapp",
        body.model_dump(), 200, _do)


class OAuthStartIn(BaseModel):
    redirect_uri: str = Field(..., min_length=1, max_length=500)
    scopes: Optional[List[str]] = None


@router.post("/accounts/{account_id}/oauth/start")
def oauth_start(account_id: str, body: OAuthStartIn,
                context: AccountContext = Depends(
                    require_write_account_principal)) -> Dict[str, Any]:
    _own_account(context, account_id)
    try:
        return get_service().begin_oauth(
            account_id, redirect_uri=body.redirect_uri,
            scopes=body.scopes, actor=_principal(context))
    except Exception as exc:
        raise _err(exc) from None


@callback_router.get("/oauth/callback/{service_id}")
def oauth_callback(service_id: str, code: str = Query(default=""),
                   state: str = Query(default="")) -> Dict[str, Any]:
    try:
        account = get_service().handle_oauth_callback(
            service_id, code=code, state=state)
    except OAuthStateError as exc:
        raise HTTPException(400, detail={
            "code": "oauth_state_error", "message": detail_text(str(exc)) or "连接应用错误"}) from None
    except Exception as exc:
        raise _err(exc) from None
    if type(account) is not dict:
        raise HTTPException(502, detail={
            "code": "oauth_callback_error",
            "message": "OAuth 回调结果无效"})
    return {"account_id": display_text_or(account.get("account_id")),
            "service_id": display_text_or(account.get("service_id")),
            "status": display_text_or(account.get("status"))
            or "invalid"}


@router.post("/accounts/{account_id}/revoke")
def revoke(account_id: str,
           context: AccountContext = Depends(
               require_write_account_principal)) -> Dict[str, Any]:
    _own_account(context, account_id)
    try:
        return get_service().revoke_account(
            account_id, actor=_principal(context))
    except Exception as exc:
        raise _err(exc) from None


@router.post("/accounts/{account_id}/revoke-with-provider")
def revoke_with_provider(account_id: str,
                         context: AccountContext = Depends(
                             require_write_account_principal)
                         ) -> Dict[str, Any]:
    """先服务商侧吊销再删本地（B28 缺口处置，旧 e11 等价）。"""
    _own_account(context, account_id)
    try:
        return get_service().revoke_account_with_provider(
            account_id, actor=_principal(context))
    except Exception as exc:
        raise _err(exc) from None


class OwnershipIn(BaseModel):
    # space_id 空/省略=解绑回全局（仅根账号）；company 须随 space
    space_id: Optional[str] = None
    company_id: Optional[str] = None


@router.put("/accounts/{account_id}/ownership")
def set_ownership(account_id: str, body: OwnershipIn,
                  context: AccountContext = Depends(
                      require_write_account_principal)) -> Dict[str, Any]:
    """账号改绑归属（B28 缺口处置，旧 PUT ownership 等价）。"""
    _own_account(context, account_id)
    if body.space_id:
        effective_space_scope(context, body.space_id)
    elif not _is_root(context):
        raise HTTPException(403, detail={
            "code": "root_required",
            "message": "解绑回全局仅限根账号；成员账号须绑定自己的 Space"})
    try:
        return get_service().set_account_ownership(
            account_id, space_id=body.space_id,
            company_id=body.company_id, actor=_principal(context),
            owners=_owners(context))
    except Exception as exc:
        raise _err(exc) from None


class VisibleBotsIn(BaseModel):
    visible_bots: List[str] = Field(default_factory=list)


@router.put("/accounts/{account_id}/visible-bots")
def set_visible_bots(account_id: str, body: VisibleBotsIn,
                     context: AccountContext = Depends(
                         require_write_account_principal)) -> Dict[str, Any]:
    """可见员工名单整表替换（B28 缺口处置，旧 visible-bots
    等价；落 tool-grants '*' read/allow，名单外全删）。"""
    _own_account(context, account_id)
    try:
        return get_service().set_visible_bots(
            account_id, body.visible_bots, actor=_principal(context))
    except Exception as exc:
        raise _err(exc) from None


class TestFieldIn(BaseModel):
    account_id: str = Field(..., min_length=1, max_length=200)
    operation: str = Field(..., min_length=1, max_length=100)
    bot_id: str = Field(default="", max_length=200)
    query: str = Field(default="", max_length=500)
    file_id: str = Field(default="", max_length=200)


@router.post("/test-field/run")
def test_field_run(body: TestFieldIn,
                   context: AccountContext = Depends(
                       require_account_principal)) -> Dict[str, Any]:
    """账号面测试场只读运行（B28 缺口处置，旧 test-field
    等价；写/发类 403 硬拒，未连接/未分配如实 blocked）。"""
    from src.integrations.test_field import run_account_test_field
    from src.team.store import SquadTaskStore
    _own_account(context, body.account_id)
    run = run_account_test_field(
        get_service(), account_id=body.account_id,
        operation=body.operation, bot_id=body.bot_id,
        query=body.query, file_id=body.file_id,
        team_store=SquadTaskStore(), actor=_principal(context),
        principal=_principal(context), is_root=_is_root(context))
    if run["status"] == "refused":
        raise HTTPException(status_code=403, detail={
            "code": "test_field_refused", "message": run["detail"],
            "run_id": run["run_id"]})
    return {"run": run}


@router.get("/test-field/runs")
def test_field_runs(limit: int = Query(default=20, ge=1, le=100),
                    context: AccountContext = Depends(
                        require_account_principal)) -> Dict[str, Any]:
    """测试场运行记录（与旧面同表；Space 成员门同旧口径）。"""
    from src.integrations.test_field import list_runs
    from .space_guard import viewer_visible_space_ids
    visible = viewer_visible_space_ids(context)
    runs = list_runs(get_center(), limit=100)
    if visible is not None:
        allowed = {display_text_or(s) for s in visible
                   if display_text_or(s)} \
            if type(visible) in (list, tuple, set, frozenset) else set()
        runs = [r for r in runs if type(r) is dict
                and (not display_text_or(r.get("space_id"))
                     or display_text_or(r.get("space_id")) in allowed)]
    runs = runs[:limit]
    return {"runs": runs, "count": len(runs)}


class DisableIn(BaseModel):
    disabled: bool = True


@router.post("/accounts/{account_id}/disable")
def disable(account_id: str, body: DisableIn,
            context: AccountContext = Depends(
                require_write_account_principal)) -> Dict[str, Any]:
    _own_account(context, account_id)
    try:
        return get_service().set_disabled(
            account_id, body.disabled, actor=_principal(context))
    except Exception as exc:
        raise _err(exc) from None


class SpaceGrantIn(BaseModel):
    space_id: str = Field(..., min_length=1, max_length=200)
    company_id: Optional[str] = None
    max_access: str = "read"
    enabled: bool = True


@router.put("/accounts/{account_id}/space-grants")
def set_space_grant(account_id: str, body: SpaceGrantIn,
                    context: AccountContext = Depends(
                        require_write_account_principal)) -> Dict[str, Any]:
    _own_account(context, account_id)
    effective_space_scope(context, body.space_id)
    try:
        return get_service().set_space_grant(
            account_id, space_id=body.space_id,
            company_id=body.company_id, max_access=body.max_access,
            enabled=body.enabled, actor=_principal(context),
            owners=_owners(context))
    except Exception as exc:
        raise _err(exc) from None


class ToolGrantIn(BaseModel):
    agent_id: str = Field(..., min_length=1, max_length=200)
    tool_id: str = Field(..., min_length=1, max_length=200)
    access: str = "read"
    policy: str = "allow"


@router.put("/accounts/{account_id}/tool-grants")
def set_tool_grant(account_id: str, body: ToolGrantIn,
                   context: AccountContext = Depends(
                       require_write_account_principal)) -> Dict[str, Any]:
    _own_account(context, account_id)
    try:
        return get_service().set_tool_grant(
            account_id, agent_id=body.agent_id, tool_id=body.tool_id,
            access=body.access, policy=body.policy,
            actor=_principal(context))
    except Exception as exc:
        raise _err(exc) from None


class AuthorizeIn(BaseModel):
    agent_id: str = Field(..., min_length=1, max_length=200)
    tool_id: str = Field(..., min_length=1, max_length=200)
    operation: str = "read"
    space_id: Optional[str] = None
    create_approval: bool = False


@router.post("/accounts/{account_id}/authorize")
def authorize(account_id: str, body: AuthorizeIn,
              context: AccountContext = Depends(
                  require_account_principal)) -> Dict[str, Any]:
    """三级权限裁定（只回裁定，永不回凭证）。Activepieces
    piece 账号同口径：写操作对外发送敏感恒问、必经员工工具
    授权面，预检裁定不冒充可直执行。"""
    account = _own_account(context, account_id)
    if body.space_id:
        effective_space_scope(context, body.space_id)
    from src.integrations.activepieces.adapter import (
        SERVICE_ID as _AP_SERVICE_ID,
    )
    is_piece = account.get("service_id") == _AP_SERVICE_ID
    try:
        return get_service().authorize(
            account_id, agent_id=body.agent_id, tool_id=body.tool_id,
            operation=body.operation, space_id=body.space_id,
            principal=_principal(context), is_root=_is_root(context),
            create_approval=body.create_approval,
            actor=_principal(context),
            operation_type=("external_send"
                            if is_piece and body.operation == "write"
                            else None),
            require_permission_center=is_piece)
    except Exception as exc:
        raise _err(exc) from None


def _upstream_probe(account, raw):
    """真实上游探活（有验证端点的服务）；无能力/无法确认返
    None，健康检查按本地口径处理，不升格不降级。

    Activepieces 本地运行时无凭据：探活即版本锁 probe
    （runtime_available），通过才保持/升 connected，失败降
    degraded——绝不以本地无凭据检查冒充已验证。"""
    from src.integrations.activepieces.adapter import (
        SERVICE_ID as _AP_SERVICE_ID, runtime_available,
    )

    if type(account) is not dict:
        return None
    if account.get("service_id") == _AP_SERVICE_ID:
        ok = true_flag(runtime_available())
        return (True, "local_runtime_probe_ok", "") if ok else (
            False, "local_runtime_probe_failed",
            "local_runtime_probe_failed")
    doc = credential_doc_or_none(raw)
    if doc is not None:
        material = credential_or_none(doc.get("access_token"),
                                      space=True) or ""
    elif type(raw) is str and raw.strip().startswith("{"):
        return None  # 坏/重复键 JSON 绝不换令牌探活
    else:
        material = credential_or_none(raw, space=True) or ""
    if not material:
        return None
    service_id = display_text_or(account.get("service_id"))
    if not service_id:
        return None
    verdict = verify_api_key_upstream(service_id, material)
    if verdict is True:
        return (True, "upstream_probe_ok", "")
    if verdict is False:
        return (False, "upstream_rejected", "probe_failed")
    return None


@router.post("/accounts/{account_id}/health-check")
def health_check(account_id: str,
                 context: AccountContext = Depends(
                     require_write_account_principal)) -> Dict[str, Any]:
    _own_account(context, account_id)
    try:
        return get_service().health_check(
            account_id, probe=_upstream_probe,
            actor=_principal(context))
    except Exception as exc:
        raise _err(exc) from None


@router.post("/health-check-all")
def health_check_all(space_id: Optional[str] = Query(default=None,
                                                     max_length=200),
                     context: AccountContext = Depends(
                         require_write_account_principal)
                     ) -> Dict[str, Any]:
    filters = _list_filters(context, space_id)
    results = get_service().health_check_all(
        probe=_upstream_probe, actor=_principal(context), **filters)
    return {"results": results, "count": len(results)}


@router.get("/exceptions")
def exceptions(space_id: Optional[str] = Query(default=None,
                                               max_length=200),
               context: AccountContext = Depends(
                   require_account_principal)) -> Dict[str, Any]:
    filters = _list_filters(context, space_id)
    return get_service().exception_center(**filters)


@router.post("/exceptions/{incident_id}/ack")
def ack_incident(incident_id: int,
                 context: AccountContext = Depends(
                     require_write_account_principal)) -> Dict[str, Any]:
    try:
        return get_service().ack_incident(
            incident_id, actor=_principal(context))
    except Exception as exc:
        raise _err(exc) from None


@router.post("/exceptions/{incident_id}/resolve")
def resolve_incident(incident_id: int,
                     context: AccountContext = Depends(
                         require_write_account_principal)) -> Dict[str, Any]:
    try:
        return get_service().resolve_incident(
            incident_id, actor=_principal(context))
    except Exception as exc:
        raise _err(exc) from None
