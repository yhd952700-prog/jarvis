"""连接中心 HTTP 面（S3-3 CONNCTR，后端先行；合并 UI 排 A3 后，本文件不含 UI）。

端点前缀 /v1/connection-center：
  GET    ""                              聚合列表（中心+integrations+MCP 只读聚合）
  GET    "/{service_id}"                 详情
  POST   "/{service_id}/revoke"          一键撤销（删凭据+置失效+审计）
  PUT    "/{service_id}/visible-bots"    设置 Bot 可见名单
  POST   "/{service_id}/oauth/start"     发起 OAuth 授权码流（返回 authorize_url+state）
  GET    "/oauth/callback/{service_id}"  本机 OAuth 回调（state 校验→换 token→存 vault）
  POST   "/wordpress/connect"            WordPress 应用密码连接（不经 OAuth、不收站点密码以外的口径）
  POST   "/notion/connect"               Notion 内部 Integration token 连接（API Key 型，不走 OAuth；提交时实测 GET users/me 校验）
  POST   "/test-field/run"              真实工作测试场只读运行（禁外发）
  GET    "/test-field/runs"             测试场运行记录（重启保留）
  GET    "/google-drive/files"          Drive 只读列/搜（员工分配校验）
  POST   "/slack/connect"                 Slack Bot Token + Signing Secret 连接（不经 OAuth、不走环境变量）
审批衔接：连接/撤销是写操作，路由在 main.py 挂 _require_human；技能包
首次运行授权仍走 skill_runtime 既有审批，本面不新增执行入口。
例外只有 OAuth 回调（``callback_router``）：浏览器重定向不带 bearer，
鉴权靠 state + code 一次性交换，在 main.py 里单独挂载、不挂全局
_require_human（2026-12-02 GitHub 小建造修复，见
tests/gateway/test_connection_center_callback_mount_s3.py）。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from urllib.error import URLError

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field

from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.integrations.base_adapter import IntegrationError
from src.integrations.connection_center import (
    ConnectionCenter, ConnectionOtherSpaceError, OAuthStateError,
    aggregate_statuses,
)
from src.company_space import IsolationError
from src.security.secret_store import SecretBackendUnavailable
from .space_guard import effective_space_scope, viewer_visible_space_ids
from .display import UserReadableHTTPException
from .idempotency import idempotent_response

router = APIRouter(prefix="/v1/connection-center", tags=["connection-center"])

# OAuth 回调小路由：浏览器重定向不带 bearer，鉴权靠 state + code 一次性
# 交换（state 是服务端内存随机值、回调时校验，是有效的 CSRF 防护），
# 所以它不挂全局 _require_human，在 main.py 里单独挂载；其余管理端点
# 仍在主路由上、继续要求人类鉴权（与 channels webhook 同款做法）。
callback_router = APIRouter(prefix="/v1/connection-center", tags=["connection-center"])

_center_singleton: Optional[ConnectionCenter] = None


def get_center() -> ConnectionCenter:
    global _center_singleton
    if _center_singleton is None:
        _center_singleton = ConnectionCenter()
    return _center_singleton


def set_center(center: Optional[ConnectionCenter]) -> None:
    """测试注入 stub 中心/vault。"""
    global _center_singleton
    _center_singleton = center


def _owners(context: AccountContext):
    subtree = getattr(context, "subtree", None)
    return list(subtree) if subtree else [context.principal]


def _space_not_found(exc: Exception = None) -> HTTPException:
    if exc is not None and str(exc) == "agent_not_found":
        return HTTPException(status_code=404, detail={
            "code": "agent_not_found",
            "message": "找不到该员工，或员工不在该 Space"})
    return HTTPException(status_code=404, detail={
        "code": "company_or_space_not_found", "message": "找不到该公司/Space"})


def _space_isolation(exc: Exception) -> HTTPException:
    return HTTPException(status_code=403, detail={
        "code": "space_isolation", "message": str(exc)})


def _owner_required(msg: str) -> HTTPException:
    return HTTPException(status_code=403, detail={
        "code": "owner_required", "message": msg})


def _guard_member_space_write(context: AccountContext, space_id) -> None:
    """成员写连接必须绑定自己 Space：global_legacy（全局可见、
    未隔离）的创建/解绑是 Owner 管理面，成员不得造全局条目。"""
    if not getattr(context, "is_root", True) and not str(space_id or "").strip():
        raise _owner_required(
            "非主人账号连接须绑定自己的 Space，不能创建全局旧条目。")


def _guard_legacy_entry_write(context: AccountContext, service_id: str) -> None:
    """global_legacy 条目的撤销/可见/改绑是 Owner 管理面：成员
    不得借自报 Space 上下文动全局条目（legacy 对任何 Space 可见）。"""
    if getattr(context, "is_root", True):
        return
    entry = get_center().get(service_id)
    if entry is not None and (entry.get("ownership") or {}).get("scope") != "space":
        raise _owner_required("全局旧条目仅限主人账号管理。")


def _eff_write_scope(context: AccountContext, raw, service_id: str):
    """写面 Space 上下文：给定须属子树；根省略不限域；成员省略时
    按条目自身归属解析（自己 Space 条目可动、他 Space 404、legacy
    由 _guard_legacy_entry_write 403），不因旧控制台不带 space_id
    就误伤成员自己的连接。"""
    if raw is not None:
        return effective_space_scope(context, raw)
    if getattr(context, "is_root", True):
        return None
    entry = get_center().get(service_id)
    own = ((entry or {}).get("ownership") or {}).get("space_id")
    if own:
        return effective_space_scope(context, own)
    return ""


def _guard_member_connect(context: AccountContext, space_id,
                          service_id: str) -> None:
    """成员连接：绑定自己 Space，或省略时重连自己 Space 既有条目
    （PRESERVE 保留归属）；新建/重连 legacy 条目仍仅 Owner。"""
    if getattr(context, "is_root", True) or str(space_id or "").strip():
        return
    entry = get_center().get(service_id)
    own = ((entry or {}).get("ownership") or {}).get("space_id")
    if own:
        effective_space_scope(context, own)  # 他 Space -> 404
        return
    raise _owner_required(
        "非主人账号连接须绑定自己的 Space，不能创建全局旧条目。")


@router.get("")
def list_center(space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    # ?space_id= 时跨 Space 条目不可见；旧 global_legacy 仍在且标注。
    # 省略不限域仅根账号全部空间视图；成员省略只看 legacy。
    eff = effective_space_scope(context, space_id)
    center = get_center()
    return {"connections": aggregate_statuses(center, space_id=eff),
            "center": center.list(space_id=eff)}


class TestFieldIn(BaseModel):
    service_id: str = Field(..., min_length=1, max_length=100)
    operation: str = Field(..., min_length=1, max_length=100)
    bot_id: str = Field(default="", max_length=200)
    space_id: Optional[str] = None
    query: str = Field(default="", max_length=500)
    file_id: str = Field(default="", max_length=200)


@router.post("/test-field/run")
def test_field_run(body: TestFieldIn, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    """真实工作测试场：只读白名单运行（禁真实外发）。

    写/发/删/分享类操作 403 硬拒并落审计；未连接/员工未分配
    返回 200 + status=blocked 如实阻塞，不冒充成功。每次运行
    落 Run 记录 + 审计 + [测试场] 团队任务，重启保留。
    """
    from src.integrations.test_field import run_test_field
    from src.team.store import TeamStore
    eff = effective_space_scope(context, body.space_id)
    run = run_test_field(
        get_center(), service_id=body.service_id, operation=body.operation,
        bot_id=body.bot_id, space_id=eff, query=body.query,
        file_id=body.file_id, team_store=TeamStore(),
        actor=context.principal)
    if run["status"] == "refused":
        raise HTTPException(status_code=403, detail={
            "code": "test_field_refused", "message": run["detail"],
            "run_id": run["run_id"]})
    return {"run": run}


@router.get("/test-field/runs")
def test_field_runs(limit: int = Query(default=20, ge=1, le=100), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    from src.integrations.test_field import list_runs
    # Space 成员门（backend-five20，space_guard 单权威）：运行记录
    # 带 space_id/bot_id/detail/summary——非成员只见 legacy 运行，
    # 计数同步；root 不限域。先取满上限再过滤切片，避免少返。
    visible = viewer_visible_space_ids(context)
    runs = list_runs(get_center(), limit=100)
    if visible is not None:
        allowed = {str(s) for s in visible if str(s)}
        runs = [r for r in runs
                if not str(r.get("space_id") or "")
                or str(r.get("space_id")) in allowed]
    runs = runs[:limit]
    return {"runs": runs, "count": len(runs)}


@router.get("/google-drive/files")
def drive_files(query: str = Query(default="", max_length=500), page_size: int = Query(default=20, ge=1, le=100), bot_id: str = Query(default="", max_length=200), space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    """Google Drive 只读列/搜文件。带 bot_id 时先过员工分配
    fail-closed 校验；未连接 409，撤销后旧凭证不可调用。"""
    from src.integrations.connection_center import BotNotVisibleError
    from src.integrations.google_drive import DriveClient, drive_status
    center = get_center()
    eff = effective_space_scope(context, space_id)
    st = drive_status(center, space_id=eff)
    if not st["connected"]:
        raise HTTPException(status_code=409, detail={
            "code": "not_configured",
            "message": "Google Drive 还没接通：需 Hughes 提供 Google OAuth "
                       "Client ID/Secret 并用测试账号完成 drive.readonly 授权。",
            "missing": st["missing"]})
    try:
        # 带 bot_id 走员工入口（visible_bots+Space 校验，撤销即拒）；
        # 无 bot_id 才是机主手动路径。绝不先 assert 再走 owner 取 token。
        token = (center.valid_access_token_for_bot(
                    "google-drive", bot_id, space_id=eff,
                    actor=context.principal)
                 if bot_id else center.valid_access_token(
                    "google-drive", actor=context.principal, space_id=eff))
        files = DriveClient(token).list_files(query=query, page_size=page_size)
    except BotNotVisibleError as exc:
        raise HTTPException(status_code=403, detail={
            "code": "bot_not_allocated", "message": str(exc)}) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Google Drive 只读失败：{exc}") from exc
    center.record_audit("google-drive", "drive_list_files",
                        actor=bot_id or context.principal,
                        detail=f"count={len(files)}")
    return {"files": files, "count": len(files), "readonly": True}


@router.get("/{service_id}")
def get_one(service_id: str, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    entry = get_center().get(
        service_id, space_id=effective_space_scope(context, space_id))
    if entry is None:
        raise HTTPException(status_code=404, detail=f"没有连接条目：{service_id}")
    return entry


class RevokeIn(BaseModel):
    space_id: Optional[str] = None


@router.post("/{service_id}/revoke")
def revoke(service_id: str, body: Optional[RevokeIn] = None, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    raw = space_id if space_id is not None else (body.space_id if body else None)
    eff = _eff_write_scope(context, raw, service_id)
    _guard_legacy_entry_write(context, service_id)
    try:
        return get_center().revoke(
            service_id, actor=context.principal, space_id=eff)
    except ConnectionOtherSpaceError:
        raise HTTPException(status_code=404, detail=f"没有连接条目：{service_id}")


class OwnershipIn(BaseModel):
    # space_id 空/省略=解绑回 global_legacy；company/agent 无 space 拒绝
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    agent_id: Optional[str] = None


@router.put("/{service_id}/ownership")
def set_ownership(service_id: str, body: OwnershipIn, visible_space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    """改绑/解绑归属，不触碰凭据值、响应永不回明文。目标 Space
    必须真实存在且属于调用者子树（404/403）；解绑回 global_legacy
    与动 legacy 条目仅限主人。"""
    _guard_member_space_write(context, body.space_id)
    _guard_legacy_entry_write(context, service_id)
    eff = _eff_write_scope(context, visible_space_id, service_id)
    try:
        return get_center().set_ownership(
            service_id, space_id=body.space_id, company_id=body.company_id,
            agent_id=body.agent_id, actor=context.principal,
            visible_space_id=eff, owners=_owners(context))
    except ConnectionOtherSpaceError:
        raise HTTPException(status_code=404, detail=f"没有连接条目：{service_id}")
    except LookupError as exc:
        raise _space_not_found(exc) from None
    except IsolationError as exc:
        raise _space_isolation(exc) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class VisibleBotsIn(BaseModel):
    visible_bots: List[str] = Field(default_factory=list)
    space_id: Optional[str] = None


@router.put("/{service_id}/visible-bots")
def set_visible_bots(service_id: str, body: VisibleBotsIn, context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    eff = _eff_write_scope(context, body.space_id, service_id)
    _guard_legacy_entry_write(context, service_id)
    try:
        return get_center().set_visible_bots(
            service_id, body.visible_bots, actor=context.principal,
            space_id=eff)
    except ConnectionOtherSpaceError:
        raise HTTPException(status_code=404, detail=f"没有连接条目：{service_id}")


class OAuthStartIn(BaseModel):
    redirect_uri: str = Field(..., min_length=1, max_length=500)
    scopes: Optional[List[str]] = None
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    agent_id: Optional[str] = None


@router.post("/{service_id}/oauth/start")
def oauth_start(service_id: str, body: OAuthStartIn, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    _guard_member_connect(context, body.space_id, service_id)
    try:
        return get_center().begin_oauth(service_id, redirect_uri=body.redirect_uri, scopes=body.scopes, space_id=body.space_id, company_id=body.company_id, agent_id=body.agent_id, owners=_owners(context))
    except LookupError as exc:
        raise _space_not_found(exc) from None
    except IsolationError as exc:
        raise _space_isolation(exc) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@callback_router.get("/oauth/callback/{service_id}")
def oauth_callback(service_id: str, code: str = Query(default=""), state: str = Query(default="")) -> Dict[str, Any]:
    try:
        return get_center().handle_oauth_callback(service_id, code=code, state=state)
    except OAuthStateError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class WordPressConnectIn(BaseModel):
    site_url: str = Field(..., min_length=1, max_length=500)
    username: str = Field(..., min_length=1, max_length=200)
    app_password: str = Field(..., min_length=1, max_length=500)
    visible_bots: List[str] = Field(default_factory=list)
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    agent_id: Optional[str] = None


@router.post("/wordpress/connect")
def wordpress_connect(body: WordPressConnectIn, context: AccountContext = Depends(require_account_principal), idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key")) -> Dict[str, Any]:
    """连接 wordpress（Idempotency-Key 同键同体回放，不重复校验/写凭证/审计；
    密钥指纹只入 sha256）。"""
    return idempotent_response(
        context.principal, idempotency_key, "POST",
        "/v1/connection-center/wordpress/connect", body.model_dump(), 200,
        lambda: _wordpress_connect_once(body, context))


def _wordpress_connect_once(body: WordPressConnectIn, context: AccountContext):
    # R5-15（C-0469）：建连失败不再漏成 500。connect 是存凭据操作（validator
    # 为显式可选参数，默认不做网络校验），此处只映射异常，不新增网络校验。
    _guard_member_connect(context, body.space_id, "wordpress")
    try:
        return get_center().connect_wordpress(site_url=body.site_url, username=body.username, app_password=body.app_password, visible_bots=body.visible_bots, actor=context.principal, space_id=body.space_id, company_id=body.company_id, agent_id=body.agent_id, owners=_owners(context))
    except LookupError as exc:
        raise _space_not_found(exc) from None
    except IsolationError as exc:
        raise _space_isolation(exc) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SecretBackendUnavailable as exc:
        raise UserReadableHTTPException(status_code=502, detail="凭据后端不可用，WordPress 连接暂无法保存：请先配置加密凭据存储后重试，连接未保存。") from exc
    except (URLError, OSError) as exc:
        # ConnectionError / TimeoutError 均为 OSError 子类，一并归入 502。
        raise UserReadableHTTPException(status_code=502, detail="WordPress 连接失败：无法连通站点，请检查站点地址与网络后重试，连接未保存。") from exc


class NotionConnectIn(BaseModel):
    token: str = Field(..., min_length=1, max_length=500)
    visible_bots: List[str] = Field(default_factory=list)
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    agent_id: Optional[str] = None


@router.post("/notion/connect")
def notion_connect(body: NotionConnectIn, context: AccountContext = Depends(require_account_principal), idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key")) -> Dict[str, Any]:
    """连接 notion（Idempotency-Key 同键同体回放，不重复校验/写凭证/审计；
    密钥指纹只入 sha256）。"""
    return idempotent_response(
        context.principal, idempotency_key, "POST",
        "/v1/connection-center/notion/connect", body.model_dump(), 200,
        lambda: _notion_connect_once(body, context))


def _notion_connect_once(body: NotionConnectIn, context: AccountContext):
    """连 Notion：存内部 Integration 的 secret token（API Key 型，不走 OAuth）。

    提交时默认 validator 走适配器 connect()（GET users/me）实测：
    token 无效（401/403）→ 400；网络不通 → 502。token 只发给服务器
    保存进 vault，这个页面不会再显示它。
    """
    _guard_member_connect(context, body.space_id, "notion")
    try:
        return get_center().connect_notion(token=body.token, visible_bots=body.visible_bots, actor=context.principal, space_id=body.space_id, company_id=body.company_id, agent_id=body.agent_id, owners=_owners(context))
    except LookupError as exc:
        raise _space_not_found(exc) from None
    except IsolationError as exc:
        raise _space_isolation(exc) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except IntegrationError as exc:
        # 401/403 = token 无效（填错/Integration 已删），按 400 回；
        # 其余上游错误（限速/服务端）按 502 回，不漏成 500。
        if getattr(exc, "status_code", None) in (401, 403):
            raise HTTPException(status_code=400, detail=f"Notion token 校验失败（上游返回 {exc.status_code}）：请确认 token 复制完整、Integration 仍有效。") from exc
        raise UserReadableHTTPException(status_code=502, detail="Notion 连接失败：上游服务暂时不可用或网络不通，请稍后重试，连接未保存。") from exc
    except SecretBackendUnavailable as exc:
        raise UserReadableHTTPException(status_code=502, detail="凭据后端不可用，Notion 连接暂无法保存：请先配置加密凭据存储后重试，连接未保存。") from exc
    except (URLError, OSError) as exc:
        raise UserReadableHTTPException(status_code=502, detail="Notion 连接失败：无法连通上游服务，请检查网络后重试，连接未保存。") from exc


class SlackConnectIn(BaseModel):
    bot_token: str = Field(..., min_length=1, max_length=500)
    signing_secret: str = Field(..., min_length=1, max_length=500)
    visible_bots: List[str] = Field(default_factory=list)
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    agent_id: Optional[str] = None


@router.post("/slack/connect")
def slack_connect(body: SlackConnectIn, context: AccountContext = Depends(require_account_principal), idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key")) -> Dict[str, Any]:
    """连接 slack（Idempotency-Key 同键同体回放，不重复校验/写凭证/审计；
    密钥指纹只入 sha256）。"""
    return idempotent_response(
        context.principal, idempotency_key, "POST",
        "/v1/connection-center/slack/connect", body.model_dump(), 200,
        lambda: _slack_connect_once(body, context))


def _slack_connect_once(body: SlackConnectIn, context: AccountContext):
    # Step 1 Slack 小建造（2026-12-02）：Bot Token + Signing Secret 连接，
    # 不走 OAuth、不走环境变量，凭据进 vault connctr/slack；校验失败
    # （空 Token / 非 xoxb- 开头 / 空 Signing Secret）报 400，不再漏成 500。
    _guard_member_connect(context, body.space_id, "slack")
    try:
        return get_center().connect_slack(bot_token=body.bot_token, signing_secret=body.signing_secret, visible_bots=body.visible_bots, actor=context.principal, space_id=body.space_id, company_id=body.company_id, agent_id=body.agent_id, owners=_owners(context))
    except LookupError as exc:
        raise _space_not_found(exc) from None
    except IsolationError as exc:
        raise _space_isolation(exc) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SecretBackendUnavailable as exc:
        raise UserReadableHTTPException(status_code=502, detail="凭据后端不可用，Slack 连接暂无法保存：请先配置加密凭据存储后重试，连接未保存。") from exc
    except (URLError, OSError) as exc:
        raise UserReadableHTTPException(status_code=502, detail="Slack 连接失败：无法连通上游服务，请检查网络后重试，连接未保存。") from exc
