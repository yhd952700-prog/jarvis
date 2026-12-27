"""连接 HTTP 面（A3 集成与会议组）。

* ``GET /v1/connections`` — 七个平台的接通状态（B 组设置页直接用）：
  Gmail / Google 日历 / GitHub / WhatsApp / Slack / 视频会议 / 杰夫AI。
  没接通就是 ``not_configured``，不返回假数据。
* Gmail：``POST /gmail/sync`` 读未读 → 按规则记待办**草稿**
  （等确认才建任务）；``POST /gmail/send`` 发邮件；草稿确认/驳回。
* Google 日历：读/建/改/删（官方 API），``POST /calendar/google/import``
  单向同步进本机日历；改期走 ``PATCH``。
* GitHub：``GET /github/digest`` 只读摘要（仓库/issue/PR 状态）。
* Notion：``GET /notion/search`` 搜已分享的页面/数据库、``GET /notion/pages/{page_id}``
  取单个页面（只读；建页不暴露，随审批门控后通）。
* WhatsApp：``POST /whatsapp/send``（Twilio 官方 API；24 小时窗口外
  没配模板时拒绝发送、不假装发了）。
* Slack：``POST /slack/send`` 发消息到频道（官方 Web API；写操作，
  须带已批准的审批单号）；``GET /slack/history`` 读频道历史（只读）。

所有写操作只在 Hughes 明确调用时发生；没配凭证一律 409。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from .space_guard import effective_space_scope, require_owner_admin
from src.common.filter_value import enum_filter, split_filter_list
from src.integrations.connections import connection_status, connection_statuses
from src.integrations.github_digest import github_digest
from src.integrations.google_workspace import (
    GoogleCalendarClient,
    GmailClient,
    GoogleWorkspaceNotConfiguredError,
    apply_mail_rules,
)
from src.integrations.task_drafts import TaskDraftStore, draft_out
from src.integrations.whatsapp_business import send_whatsapp_message

router = APIRouter(prefix="/v1/connections", tags=["connections"])


def _visible_accounts(context: AccountContext) -> list:
    ids = list(context.subtree)
    if context.is_root:
        ids.append("")
    return ids


def _draft_store() -> TaskDraftStore:
    return TaskDraftStore()


def _require_send_approval(approval_id: Optional[str], operation: str) -> None:
    """对外发送恒审批（CAP-02，与 Slack 同口径）：无单/未批 403 零发送。"""
    from src.integrations.approval_gate import (
        ApprovalRequiredError,
        default_gate,
    )

    if not approval_id:
        raise HTTPException(
            status_code=403,
            detail={
                "code": "approval_required",
                "message": "对外发送是写操作：须带一张已批准的审批单号（approval_id），没批就发不出去。",
            },
        )
    try:
        default_gate().require(operation, approval_id)
    except ApprovalRequiredError as exc:
        raise HTTPException(
            status_code=403,
            detail={"code": "approval_required", "message": str(exc)},
        ) from exc


def _not_configured(exc: Exception) -> HTTPException:
    return HTTPException(
        status_code=409,
        detail={"code": "not_configured", "message": str(exc)},
    )


# ---------------------------------------------------------------- 状态


@router.get("")
def list_connections() -> Dict[str, Any]:
    """七个平台的接通状态（固定顺序：gmail / calendar / github / whatsapp / slack / meet / jiefuai）。"""
    return {"connections": connection_statuses()}


@router.get("/{platform}")
def get_connection(platform: str) -> Dict[str, Any]:
    try:
        return connection_status(platform)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# ---------------------------------------------------------------- Gmail


class GmailSyncIn(BaseModel):
    max_results: int = Field(default=10, ge=1, le=50)
    rules: Optional[List[Dict[str, Any]]] = None
    space_id: Optional[str] = Field(default=None, max_length=200)


@router.post("/gmail/sync")
def sync_gmail(
    body: GmailSyncIn,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """读未读邮件 → 按规则记待办草稿（只记草稿，不建任务、不回信、不动原邮件）。"""
    eff_space = effective_space_scope(context, body.space_id)
    try:
        client = GmailClient(space_id=eff_space)
    except GoogleWorkspaceNotConfiguredError as exc:
        raise _not_configured(exc) from exc
    try:
        messages = client.list_recent_unread(max_results=body.max_results)
    except Exception as exc:  # noqa: BLE001 - 上游错误如实转 502
        raise HTTPException(status_code=502, detail=f"Gmail 读取失败：{exc}") from exc
    store = _draft_store()
    drafts: List[Dict[str, Any]] = []
    for message in messages:
        matched = apply_mail_rules(message, body.rules)
        if matched is None:
            continue
        created = store.create(
            source="gmail",
            title=matched["title"],
            detail=matched["detail"],
            external_ref=matched["external_ref"],
            from_label=matched["from_label"],
            account_id=context.principal,
        )
        if created.get("_created"):
            drafts.append(draft_out(created))
    return {
        "read": len(messages),
        "drafts_created": len(drafts),
        "drafts": drafts,
        "note": "草稿等你在操作台确认后才正式建任务；没命中的邮件只读不处理。",
    }


class GmailSendIn(BaseModel):
    to: str = Field(..., min_length=1, max_length=200)
    subject: str = Field(..., min_length=1, max_length=200)
    body: str = Field(..., min_length=1, max_length=20000)
    space_id: Optional[str] = Field(default=None, max_length=200)
    approval_id: Optional[str] = Field(default=None, max_length=200)


@router.post("/gmail/send")
def send_gmail(
    body: GmailSendIn,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """发一封邮件（Gmail 官方 API；没配 409；对外发送恒审批 403）。"""
    eff_space = effective_space_scope(context, body.space_id)
    try:
        client = GmailClient(space_id=eff_space)
    except GoogleWorkspaceNotConfiguredError as exc:
        raise _not_configured(exc) from exc
    # 畸形字段在审批消费之前拒绝（422），不消耗审批单。
    from src.integrations.mail_imap import MailError, validate_send_fields

    try:
        validate_send_fields(body.to, body.subject, body.body)
    except MailError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _require_send_approval(body.approval_id, "connections.gmail.send")
    try:
        return client.send_message(body.to, body.subject, body.body)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Gmail 发送失败：{exc}") from exc


@router.get("/gmail/drafts")
def list_gmail_drafts(
    status: str = Query(default="draft"),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """Gmail 来的待办草稿（按账号过滤；默认只看等确认的）。"""
    try:
        status = enum_filter(status, ("draft", "confirmed", "dismissed")) or "draft"
        rows = _draft_store().list(
            account_ids=_visible_accounts(context), status=status
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    drafts = [draft_out(d) for d in rows if d["source"] == "gmail"]
    return {"drafts": drafts, "count": len(drafts)}


def _confirm_draft(draft_id: str, context: AccountContext,
                   source: str, prefix: str) -> Dict[str, Any]:
    """草稿确认唯一路径（Gmail/WhatsApp 共用）：来源不符中性
    404 零建任务；只有 CAS 赢家建小队任务（重复/并发确认不
    重复建）；建任务失败回退 draft 可重试，不卡死 confirmed。"""
    from src.team.store import SquadTaskStore

    store = _draft_store()
    existing = store.get(draft_id)
    if existing is None or existing.get("source") != source \
            or existing.get("account_id") not in _visible_accounts(context):
        raise HTTPException(status_code=404, detail="没有这条待办草稿")
    draft = store.confirm(draft_id, account_ids=_visible_accounts(context))
    if draft is None:
        raise HTTPException(status_code=404, detail="没有这条待办草稿")
    if not draft.get("_transitioned"):
        return {"draft": draft_out(draft), "task_id": None,
                "note": "这条草稿已经处理过了。"}
    try:
        task = SquadTaskStore().create_task(
            f"{prefix} {draft['title']}", context.principal
        )
    except Exception:
        store.revert_confirm(draft_id)
        raise
    return {
        "draft": draft_out(draft),
        "task_id": str(task.get("task_id") or ""),
        "note": "已正式建任务。",
    }


def _dismiss_draft(draft_id: str, context: AccountContext,
                   source: str) -> Dict[str, Any]:
    store = _draft_store()
    existing = store.get(draft_id)
    if existing is None or existing.get("source") != source \
            or existing.get("account_id") not in _visible_accounts(context):
        raise HTTPException(status_code=404, detail="没有这条待办草稿")
    draft = store.dismiss(draft_id, account_ids=_visible_accounts(context))
    if draft is None:
        raise HTTPException(status_code=404, detail="没有这条待办草稿")
    return {"draft": draft_out(draft)}


@router.post("/gmail/drafts/{draft_id}/confirm")
def confirm_gmail_draft(
    draft_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """确认一条 Gmail 待办草稿 → 正式建成小队任务（Hughes 点了才建）。"""
    return _confirm_draft(draft_id, context, "gmail", "[邮件待办]")


@router.post("/gmail/drafts/{draft_id}/dismiss")
def dismiss_gmail_draft(
    draft_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """驳回一条 Gmail 待办草稿（不建任务）。"""
    return _dismiss_draft(draft_id, context, "gmail")


# ---------------------------------------------------------------- Google 日历


@router.get("/calendar/google/events")
def list_google_events(
    time_min: str = "",
    time_max: str = "",
    space_id: Optional[str] = Query(default=None, max_length=200),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """读 Google 日历上的日程（没配 Google 账号时 409）。"""
    eff_space = effective_space_scope(context, space_id)
    try:
        client = GoogleCalendarClient(space_id=eff_space)
    except GoogleWorkspaceNotConfiguredError as exc:
        raise _not_configured(exc) from exc
    try:
        events = client.list_events(time_min=time_min, time_max=time_max)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Google 日历读取失败：{exc}") from exc
    return {"events": events, "count": len(events), "source": "google-calendar"}


class GoogleEventIn(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    start: str = Field(..., min_length=1, max_length=100)
    end: str = Field(default="", max_length=100)
    location: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=2000)
    space_id: Optional[str] = Field(default=None, max_length=200)


@router.post("/calendar/google/events", status_code=201)
def create_google_event(
    body: GoogleEventIn,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """在 Google 日历上新建日程（官方 API；没配账号时 409）。"""
    eff_space = effective_space_scope(context, body.space_id)
    try:
        client = GoogleCalendarClient(space_id=eff_space)
    except GoogleWorkspaceNotConfiguredError as exc:
        raise _not_configured(exc) from exc
    try:
        return client.create_event(
            body.title, body.start, body.end, body.location, body.description
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Google 日历新建失败：{exc}") from exc


class GoogleEventPatch(BaseModel):
    title: Optional[str] = Field(default=None, max_length=200)
    start: Optional[str] = Field(default=None, max_length=100)
    end: Optional[str] = Field(default=None, max_length=100)
    location: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    space_id: Optional[str] = Field(default=None, max_length=200)


@router.patch("/calendar/google/events/{event_id}")
def update_google_event(
    event_id: str,
    body: GoogleEventPatch,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """改期/改 Google 日程（只传要改的字段；没配账号时 409）。"""
    eff_space = effective_space_scope(context, body.space_id)
    try:
        client = GoogleCalendarClient(space_id=eff_space)
    except GoogleWorkspaceNotConfiguredError as exc:
        raise _not_configured(exc) from exc
    fields = {k: v for k, v in body.model_dump(exclude_unset=True).items()
              if v is not None and k != "space_id"}
    if not fields:
        raise HTTPException(status_code=400, detail="没给要改的字段")
    try:
        return client.update_event(event_id, **fields)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Google 日历修改失败：{exc}") from exc


@router.delete("/calendar/google/events/{event_id}")
def delete_google_event(
    event_id: str,
    space_id: Optional[str] = Query(default=None, max_length=200),
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """删 Google 日程（官方 API；没配账号时 409；没有这条时 404）。"""
    eff_space = effective_space_scope(context, space_id)
    try:
        client = GoogleCalendarClient(space_id=eff_space)
    except GoogleWorkspaceNotConfiguredError as exc:
        raise _not_configured(exc) from exc
    try:
        deleted = client.delete_event(event_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Google 日历删除失败：{exc}") from exc
    if not deleted:
        raise HTTPException(status_code=404, detail="Google 日历上没有这条日程")
    return {"deleted": True, "id": event_id}


class GoogleImportIn(BaseModel):
    time_min: str = Field(default="", max_length=100)
    time_max: str = Field(default="", max_length=100)
    space_id: Optional[str] = Field(default=None, max_length=200)


@router.post("/calendar/google/import")
def import_google_calendar(
    body: GoogleImportIn,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """把 Google 日历同步进本机日历（单向拉取、按 Google 事件 id 去重；本机改的不回写）。"""
    from src.calendar_ledger.calendar_store import CalendarStore

    eff_space = effective_space_scope(context, body.space_id)
    try:
        client = GoogleCalendarClient(space_id=eff_space)
    except GoogleWorkspaceNotConfiguredError as exc:
        raise _not_configured(exc) from exc
    try:
        count = client.import_to_local(
            CalendarStore(), time_min=body.time_min, time_max=body.time_max
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Google 日历同步失败：{exc}") from exc
    return {
        "imported": count,
        "note": "单向拉取：Google → 本机。本机改的日程不回写 Google（双向同步以后再做）。",
    }


# ---------------------------------------------------------------- GitHub


@router.get("/github/digest")
def get_github_digest(
    repos: List[str] = Query(default=[]),
    space_id: Optional[str] = Query(default=None, max_length=200),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """GitHub 只读摘要：仓库动态、open issue / PR 状态（没配令牌时 409）。

    凭据两路：环境变量 PAT 优先；PAT 未配时落到连接中心 github 连接
    （OAuth 路）。两路都没有时 409，不编数据。
    """
    from src.gateway.connect_apps import get_center
    from src.integrations.github_digest import is_github_configured

    center = get_center()
    space_id = effective_space_scope(context, space_id)
    if not is_github_configured(center=center, space_id=space_id):
        raise HTTPException(
            status_code=409,
            detail={
                "code": "not_configured",
                "message": "GitHub 还没接通：请先把个人访问令牌填进 JARVIS_GITHUB_TOKEN，或在连接中心连 GitHub（OAuth）。",
            },
        )
    return github_digest(split_filter_list(repos) or None,
                         center=center, space_id=space_id)


# ---------------------------------------------------------------- Notion


@router.get("/notion/search")
def search_notion_pages(
    query: str = Query(default="", max_length=2000),
    page_size: int = Query(default=20, ge=1, le=100),
    space_id: Optional[str] = Query(default=None, max_length=200),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """搜 Notion 里已分享给 Integration 的页面与数据库（只读）。

    没接通时 409，不编数据；上游调不通时错误如实带在 ``error`` 里。
    """
    from src.gateway.connect_apps import get_center
    from src.integrations.notion_connect import is_notion_configured, search_notion

    center = get_center()
    space_id = effective_space_scope(context, space_id)
    if not is_notion_configured(center=center, space_id=space_id):
        raise HTTPException(
            status_code=409,
            detail={
                "code": "not_configured",
                "message": "Notion 还没接通：请先在 Notion 里建一个内部 Integration，把它的 secret token 填进 Jarvis 连接中心，并把要用的页面/数据库分享给它。",
            },
        )
    return search_notion(query, center=center, page_size=page_size, space_id=space_id)


@router.get("/notion/pages/{page_id}")
def get_notion_page_endpoint(
    page_id: str,
    space_id: Optional[str] = Query(default=None, max_length=200),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """取 Notion 里一个已分享页面的标题、链接与属性（只读）。

    没接通时 409；页面不存在或没分享给 Integration 时 404；上游
    其他错误 502。不编数据。
    """
    from src.gateway.connect_apps import get_center
    from src.integrations.base_adapter import IntegrationError
    from src.integrations.notion_connect import get_notion_page, is_notion_configured

    center = get_center()
    space_id = effective_space_scope(context, space_id)
    if not is_notion_configured(center=center, space_id=space_id):
        raise HTTPException(
            status_code=409,
            detail={
                "code": "not_configured",
                "message": "Notion 还没接通：请先在 Notion 里建一个内部 Integration，把它的 secret token 填进 Jarvis 连接中心，并把要用的页面/数据库分享给它。",
            },
        )
    try:
        return get_notion_page(page_id, center=center, space_id=space_id)
    except IntegrationError as exc:
        if getattr(exc, "status_code", None) == 404:
            raise HTTPException(status_code=404, detail=f"Notion 上没有这个页面，或它没分享给 Integration：{page_id}") from exc
        raise HTTPException(status_code=502, detail=f"Notion 读取失败：{exc}") from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Notion 读取失败：{exc}") from exc


# ---------------------------------------------------------------- WhatsApp


@router.get("/whatsapp/drafts")
def list_whatsapp_drafts(
    status: str = Query(default="draft"),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """WhatsApp 里 Owner 说“任务：…”记下的待办草稿（等确认才建任务）。"""
    try:
        status = enum_filter(status, ("draft", "confirmed", "dismissed")) or "draft"
        rows = _draft_store().list(
            account_ids=_visible_accounts(context), status=status
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    drafts = [draft_out(d) for d in rows if d["source"] == "whatsapp"]
    return {"drafts": drafts, "count": len(drafts)}


@router.post("/whatsapp/drafts/{draft_id}/confirm")
def confirm_whatsapp_draft(
    draft_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """确认一条 WhatsApp 待办草稿 → 正式建成小队任务。

    此前 WhatsApp 草稿只有列表面、无确认面（只能借 Gmail 面
    误确认）；与 Gmail 共用 _confirm_draft 唯一路径。"""
    return _confirm_draft(draft_id, context, "whatsapp", "[WhatsApp待办]")


@router.post("/whatsapp/drafts/{draft_id}/dismiss")
def dismiss_whatsapp_draft(
    draft_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """驳回一条 WhatsApp 待办草稿（不建任务）。"""
    return _dismiss_draft(draft_id, context, "whatsapp")


class WhatsAppSendIn(BaseModel):
    to: str = Field(..., min_length=1, max_length=100)
    text: str = Field(..., min_length=1, max_length=4000)
    within_24h_window: bool = Field(default=True)
    approval_id: Optional[str] = Field(default=None, max_length=200)


@router.post("/whatsapp/send")
def send_whatsapp(
    body: WhatsAppSendIn,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """给 WhatsApp 发消息（Twilio 官方 API）。

    24 小时窗口外且没配模板 SID 时返回 ``sent: false`` +
    ``reason: template_required``（不假装发了）。env 全局通道、
    无可绑 Space 的中心条目：仅 owner 本人可发，成员不得以
    owner 身份发送（fail-closed）。
    """
    require_owner_admin(context)
    from src.ai.channels import ChannelNotConfiguredError, is_configured

    if not is_configured("whatsapp"):
        raise HTTPException(
            status_code=409,
            detail={
                "code": "not_configured",
                "message": "WhatsApp 还没接通：请先按设置 → 连接里的步骤配好 Twilio 账号信息。",
            },
        )
    _require_send_approval(body.approval_id, "connections.whatsapp.send")
    try:
        result = send_whatsapp_message(
            body.to, body.text, within_24h_window=body.within_24h_window
        )
    except ChannelNotConfiguredError as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": "not_configured", "message": str(exc)},
        ) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"WhatsApp 发送失败：{exc}") from exc
    return result


# ---------------------------------------------------------------- Slack


class SlackSendIn(BaseModel):
    space_id: Optional[str] = Field(default=None, max_length=200)
    channel: str = Field(..., min_length=1, max_length=200)
    text: str = Field(..., min_length=1, max_length=4000)
    blocks: Optional[List[Dict[str, Any]]] = None
    thread_ts: Optional[str] = Field(default=None, max_length=100)
    approval_id: Optional[str] = Field(default=None, max_length=200)


@router.post("/slack/send")
def send_slack(
    body: SlackSendIn,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """给 Slack 频道发消息（官方 Web API）。

    写操作：须带一张已批准的审批单号（``approval_id``）；没带单号
    或单号未批准时 403，适配器中央审批门 fail-closed，方法体不执行。
    """
    from src.gateway.connect_apps import get_center
    from src.integrations.approval_gate import (
        ApprovalRequiredError,
        approval_context,
    )
    from src.integrations.slack_status import _default_client, is_slack_configured

    center = get_center()
    eff_space = effective_space_scope(context, body.space_id)
    if not is_slack_configured(center=center, space_id=eff_space):
        raise HTTPException(
            status_code=409,
            detail={
                "code": "not_configured",
                "message": "Slack 还没接通：请先在连接中心连 Slack（Bot Token + Signing Secret）。",
            },
        )
    if not body.approval_id:
        raise HTTPException(
            status_code=403,
            detail={
                "code": "approval_required",
                "message": "发消息是写操作：须带一张已批准的审批单号（approval_id），没批就发不出去。",
            },
        )
    try:
        client = _default_client(center=center, space_id=eff_space)
    except RuntimeError as exc:
        raise _not_configured(exc) from exc
    try:
        with approval_context(body.approval_id):
            if body.blocks:
                result = client.send_blocks(
                    body.channel, body.blocks, thread_ts=body.thread_ts
                )
            else:
                result = client.send_text(
                    body.channel, body.text, thread_ts=body.thread_ts
                )
    except ApprovalRequiredError as exc:
        raise HTTPException(
            status_code=403,
            detail={"code": "approval_required", "message": str(exc)},
        ) from exc
    except Exception as exc:  # noqa: BLE001 - 上游错误如实转 502
        raise HTTPException(status_code=502, detail=f"Slack 发送失败：{exc}") from exc
    return result


@router.get("/slack/history")
def list_slack_history(
    channel: str = Query(..., min_length=1, max_length=200),
    limit: int = Query(default=20, ge=1, le=100),
    space_id: Optional[str] = Query(default=None, max_length=200),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """读 Slack 频道历史（只读，不用审批；没接通时 409，不编消息）。"""
    from src.gateway.connect_apps import get_center
    from src.integrations.slack_status import _default_client, is_slack_configured

    center = get_center()
    space_id = effective_space_scope(context, space_id)
    if not is_slack_configured(center=center, space_id=space_id):
        raise HTTPException(
            status_code=409,
            detail={
                "code": "not_configured",
                "message": "Slack 还没接通：请先在连接中心连 Slack（Bot Token + Signing Secret）。",
            },
        )
    try:
        client = _default_client(center=center, space_id=space_id)
    except RuntimeError as exc:
        raise _not_configured(exc) from exc
    try:
        messages, next_cursor = client.get_channel_history(channel, limit=limit)
    except Exception as exc:  # noqa: BLE001 - 上游错误如实转 502
        raise HTTPException(status_code=502, detail=f"Slack 读取频道历史失败：{exc}") from exc
    return {"channel": channel, "messages": messages, "count": len(messages), "next_cursor": next_cursor}
