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

from fastapi import APIRouter, Depends, HTTPException, Query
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
from src.security.secret_store import SecretBackendUnavailable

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


@router.get("")
def list_center(space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    # ?space_id= 时跨 Space 条目不可见；旧 global_legacy 仍在且标注
    center = get_center()
    return {"connections": aggregate_statuses(center, space_id=space_id),
            "center": center.list(space_id=space_id)}


@router.get("/{service_id}")
def get_one(service_id: str, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    entry = get_center().get(service_id, space_id=space_id)
    if entry is None:
        raise HTTPException(status_code=404, detail=f"没有连接条目：{service_id}")
    return entry


class RevokeIn(BaseModel):
    space_id: Optional[str] = None


@router.post("/{service_id}/revoke")
def revoke(service_id: str, body: Optional[RevokeIn] = None, space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    try:
        return get_center().revoke(
            service_id, actor=context.principal,
            space_id=space_id if space_id is not None
            else (body.space_id if body else None))
    except ConnectionOtherSpaceError:
        raise HTTPException(status_code=404, detail=f"没有连接条目：{service_id}")


class OwnershipIn(BaseModel):
    # space_id 空/省略=解绑回 global_legacy；company/agent 无 space 拒绝
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    agent_id: Optional[str] = None


@router.put("/{service_id}/ownership")
def set_ownership(service_id: str, body: OwnershipIn, visible_space_id: Optional[str] = Query(default=None, max_length=200), context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    """改绑/解绑归属，不触碰凭据值、响应永不回明文。"""
    try:
        return get_center().set_ownership(
            service_id, space_id=body.space_id, company_id=body.company_id,
            agent_id=body.agent_id, actor=context.principal,
            visible_space_id=visible_space_id)
    except ConnectionOtherSpaceError:
        raise HTTPException(status_code=404, detail=f"没有连接条目：{service_id}")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class VisibleBotsIn(BaseModel):
    visible_bots: List[str] = Field(default_factory=list)
    space_id: Optional[str] = None


@router.put("/{service_id}/visible-bots")
def set_visible_bots(service_id: str, body: VisibleBotsIn, context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    try:
        return get_center().set_visible_bots(
            service_id, body.visible_bots, actor=context.principal,
            space_id=body.space_id)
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
    try:
        return get_center().begin_oauth(service_id, redirect_uri=body.redirect_uri, scopes=body.scopes, space_id=body.space_id, company_id=body.company_id, agent_id=body.agent_id)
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
def wordpress_connect(body: WordPressConnectIn, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    # R5-15（C-0469）：建连失败不再漏成 500。connect 是存凭据操作（validator
    # 为显式可选参数，默认不做网络校验），此处只映射异常，不新增网络校验。
    try:
        return get_center().connect_wordpress(site_url=body.site_url, username=body.username, app_password=body.app_password, visible_bots=body.visible_bots, actor=context.principal, space_id=body.space_id, company_id=body.company_id, agent_id=body.agent_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SecretBackendUnavailable as exc:
        raise HTTPException(status_code=502, detail=f"凭据后端不可用，WordPress 连接暂无法保存：{exc}") from exc
    except (URLError, OSError) as exc:
        # ConnectionError / TimeoutError 均为 OSError 子类，一并归入 502。
        raise HTTPException(status_code=502, detail=f"WordPress 连接失败：{exc}") from exc


class NotionConnectIn(BaseModel):
    token: str = Field(..., min_length=1, max_length=500)
    visible_bots: List[str] = Field(default_factory=list)
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    agent_id: Optional[str] = None


@router.post("/notion/connect")
def notion_connect(body: NotionConnectIn, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    """连 Notion：存内部 Integration 的 secret token（API Key 型，不走 OAuth）。

    提交时默认 validator 走适配器 connect()（GET users/me）实测：
    token 无效（401/403）→ 400；网络不通 → 502。token 只发给服务器
    保存进 vault，这个页面不会再显示它。
    """
    try:
        return get_center().connect_notion(token=body.token, visible_bots=body.visible_bots, actor=context.principal, space_id=body.space_id, company_id=body.company_id, agent_id=body.agent_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except IntegrationError as exc:
        # 401/403 = token 无效（填错/Integration 已删），按 400 回；
        # 其余上游错误（限速/服务端）按 502 回，不漏成 500。
        if getattr(exc, "status_code", None) in (401, 403):
            raise HTTPException(status_code=400, detail=f"Notion token 校验失败（上游返回 {exc.status_code}）：请确认 token 复制完整、Integration 仍有效。") from exc
        raise HTTPException(status_code=502, detail=f"Notion 连接失败：{exc}") from exc
    except SecretBackendUnavailable as exc:
        raise HTTPException(status_code=502, detail=f"凭据后端不可用，Notion 连接暂无法保存：{exc}") from exc
    except (URLError, OSError) as exc:
        raise HTTPException(status_code=502, detail=f"Notion 连接失败：{exc}") from exc
class SlackConnectIn(BaseModel):
    bot_token: str = Field(..., min_length=1, max_length=500)
    signing_secret: str = Field(..., min_length=1, max_length=500)
    visible_bots: List[str] = Field(default_factory=list)
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    agent_id: Optional[str] = None


@router.post("/slack/connect")
def slack_connect(body: SlackConnectIn, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    # Step 1 Slack 小建造（2026-12-02）：Bot Token + Signing Secret 连接，
    # 不走 OAuth、不走环境变量，凭据进 vault connctr/slack；校验失败
    # （空 Token / 非 xoxb- 开头 / 空 Signing Secret）报 400，不再漏成 500。
    try:
        return get_center().connect_slack(bot_token=body.bot_token, signing_secret=body.signing_secret, visible_bots=body.visible_bots, actor=context.principal, space_id=body.space_id, company_id=body.company_id, agent_id=body.agent_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SecretBackendUnavailable as exc:
        raise HTTPException(status_code=502, detail=f"凭据后端不可用，Slack 连接暂无法保存：{exc}") from exc
    except (URLError, OSError) as exc:
        raise HTTPException(status_code=502, detail=f"Slack 连接失败：{exc}") from exc
