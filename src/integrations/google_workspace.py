"""Google 官方接口：Gmail + Google Calendar（A3 集成与会议组）。

走的路（只走官方接口，不走任何野路子）：
* Gmail REST API v1（``https://gmail.googleapis.com/gmail/v1``），
  OAuth 2.0 Bearer 鉴权；
* Google Calendar API v3（``https://www.googleapis.com/calendar/v3``），
  同一个 OAuth 令牌、同一套 Google 账号（跟 Hughes 的 Gmail/日历一套）。

凭证（Gmail，见 ``docs/connections-routes.md``）：
* 首选连接中心 gmail 连接：设置页 → 连接 → Gmail 点连接、浏览器点
  允许之后，refresh token 由连接中心保管，access token 过期自动刷新，
  长期可用，不用手动贴 token。本模块不存 refresh token、不代他登录。
* 后备环境变量 ``JARVIS_GOOGLE_ACCESS_TOKEN`` — Google OAuth access token
  （部署环境里填；access token 会过期，长期用请走上面那条连接中心路）。
  E11（2026-12-10）：显式撤销 gmail 连接后该后备即失效（连接中心
  ``env_fallback_revoked`` 标志），重新 OAuth 连接后恢复——撤销即断开。
* ``JARVIS_GOOGLE_CALENDAR_ID`` — 日历 ID，默认 ``primary``。
  （日历仍只认环境变量，不走连接中心 gmail 凭据——gmail scope 调不了
  Calendar API。）

诚实规则（全模块通用）：
* 没配 token 时一切读/写都返回 ``not_configured``，**不返回假数据**；
  HTTP 层对应 409（没配好），不是 200 配一段编出来的邮件/日程。
* 客户端构造时不联网；只有调用方法时才发请求。测试用 ``transport``
  注入假的 httpx transport，不碰真网、不碰真 Key。
* 邮件/日程内容只在内存里流转，不写日志、不进审计正文。
"""

from __future__ import annotations

import base64
from email.utils import parseaddr
from typing import Any, Dict, List, Optional

from src.common.env_parse import env_str as _env
from src.common.path_quote import quote_segment
from src.common.iso_time import parse_iso_datetime
from src.common.http_client import httpx_client

GMAIL_BASE = "https://gmail.googleapis.com/gmail/v1"
CALENDAR_BASE = "https://www.googleapis.com/calendar/v3"

#: 凭证环境变量（只判断“配了没有”，永远不读出、不记录、不返回 token 本身）。
GOOGLE_ACCESS_TOKEN_ENV = "JARVIS_GOOGLE_ACCESS_TOKEN"
GOOGLE_CALENDAR_ID_ENV = "JARVIS_GOOGLE_CALENDAR_ID"


class GoogleWorkspaceNotConfiguredError(RuntimeError):
    """Google 账号还没接通：token 没配。"""


def _default_center() -> Any:
    """默认连接中心实例（生产路径；构造失败返回 None，不阻断环境变量后备）。"""
    try:
        from .connection_center import ConnectionCenter

        return ConnectionCenter()
    except Exception:
        return None


def _center_token(service_id: str, center: Any = None, space_id: Any = None) -> Optional[str]:
    """连接中心取该服务有效 access token（过期自动 refresh；无连接/失败返回 None）。"""
    cc = center if center is not None else _default_center()
    if cc is None:
        return None
    try:
        from .connect_apps import account_token
        return account_token(cc, service_id, space_id)
    except Exception:
        return None


def is_google_configured(center: Any = None, space_id: Any = None) -> bool:
    """Google OAuth token 配了没有（只返回布尔值）。

    连接中心 gmail 已连接即算配好，环境变量作后备。注意：这里只答
    “Gmail 是否接通”；日历仍只认环境变量（见模块 docstring）。

    E11（2026-12-10）：显式撤销 gmail 连接后环境变量后备即失效，
    本函数同步返回 False（状态面与调用面一致，撤销后不再显示“已接通”）。
    """
    # env 后备是 owner 全局凭证：仅不限域（space_id=None，root/内部
    # 路径）算接通；给定 Space 作用域（含 "" 成员省略）只认中心条目
    # 的 Space 归属，成员不得借 env 以 owner 身份调用。
    if space_id is None and _env(GOOGLE_ACCESS_TOKEN_ENV) \
            and not _env_fallback_revoked(center, "gmail"):
        return True
    cc = center if center is not None else _default_center()
    if cc is None:
        return False
    try:
        from .connect_apps import account_connected
        return account_connected(cc, "gmail", space_id)
    except Exception:
        return False


def google_calendar_id() -> str:
    return _env(GOOGLE_CALENDAR_ID_ENV) or "primary"


def google_status(center: Any = None, space_id: Any = None) -> Dict[str, Any]:
    """Gmail / Calendar 共用的接通状态（给设置页与 ``/v1/connections`` 用）。"""
    configured = is_google_configured(center, space_id)
    return {
        "configured": configured,
        "status": "configured" if configured else "not_configured",
        "route": "official_api",
        "route_label": "Google 官方 API（Gmail API + Calendar API v3，OAuth 2.0）",
        "risk": "low",
        "missing": [] if configured else [GOOGLE_ACCESS_TOKEN_ENV],
        "setup_steps": [
            "在 Google Cloud 控制台建一个 OAuth 客户端（Web 应用类型），"
            "打开 Gmail API；把 client_id / client_secret 填进部署环境的 "
            "JARVIS_GOOGLE_OAUTH_CLIENT_ID / JARVIS_GOOGLE_OAUTH_CLIENT_SECRET。",
            "在设置页 → 连接 → Gmail 点“连接”，浏览器里点“允许”"
            "（info@ 账号）；refresh token 由连接中心保管、过期自动续，"
            "长期可用。",
            "（后备）也可以把 access token 直接填进部署环境的 "
            "JARVIS_GOOGLE_ACCESS_TOKEN，但它约 1 小时过期，长期用请走上面那条。"
            "（撤销连接后该后备即失效，须重新连接。）",
            "（可选）要读的不是主日历时，把日历 ID 填进 JARVIS_GOOGLE_CALENDAR_ID，默认 primary。",
        ],
    }


def _env_fallback_revoked(center: Any = None, service_id: Optional[str] = None) -> bool:
    """E11：该服务的环境变量 token 后备路径是否已被显式撤销杀死。

    Gmail 与 Calendar 共用同一 Google token，service_id 为空时同样
    查 ``gmail``。中心不可用时返回 False（沿用既有“中心失败不阻断
    env 后备”的容错口径；撤销记录本身就在中心库里，中心不可用即无
    撤销记录可查）。
    """
    cc = center if center is not None else _default_center()
    if cc is None:
        return False
    try:
        return bool(cc.is_env_fallback_revoked(service_id or "gmail"))
    except Exception:
        return False


def _require_token(token: Optional[str], center: Any = None, service_id: Optional[str] = None, space_id: Any = None) -> str:
    """取 token 的顺序：显式传入 > 连接中心（service_id 指定时）> 环境变量。

    连接中心取不到有效 token（无连接、refresh 失败）时静默落到下一路：
    refresh 失败本身已在中心侧置 invalid + 记审计，这里不把过期 token
    交出去；环境变量为空才抛未接通。

    E11（2026-12-10）：显式撤销后环境变量后备失效——撤销只删本地凭
    据副本的旧行为下，撤销后 env token 仍可调用，用户会误以为已断开。
    现撤销置 ``env_fallback_revoked`` 标志，本函数在取 env 值前查该
    标志，被撤销即抛未接通（撤销即断开）；重新 OAuth 连接清标志后恢
    复。显式传入的 token 不受影响（调用方当次持有，不属持久后备路径）。
    """
    if token is not None:
        value = token.strip()
        if value:
            return value
        raise GoogleWorkspaceNotConfiguredError(
            "Google 账号还没接通：请先在设置 → 连接里完成 Google 授权"
            "（或填 JARVIS_GOOGLE_ACCESS_TOKEN），再读邮件/日历。"
        )
    if service_id:
        center_token = _center_token(service_id, center, space_id=space_id)
        if center_token:
            return center_token
    if space_id is not None:
        # Space 作用域内中心条目不可见即未接通：env owner 后备不进
        # Space（与 is_google_configured 同口径，fail-closed）。
        raise GoogleWorkspaceNotConfiguredError(
            "Google 账号还没接通：请先在设置 → 连接里完成 Google 授权"
            "（或填 JARVIS_GOOGLE_ACCESS_TOKEN），再读邮件/日历。"
        )
    value = _env(GOOGLE_ACCESS_TOKEN_ENV)
    if not value:
        raise GoogleWorkspaceNotConfiguredError(
            "Google 账号还没接通：请先在设置 → 连接里完成 Google 授权"
            "（或填 JARVIS_GOOGLE_ACCESS_TOKEN），再读邮件/日历。"
        )
    if _env_fallback_revoked(center, service_id):
        raise GoogleWorkspaceNotConfiguredError(
            "Google 连接已撤销：环境变量 token 已失效，请在设置 → 连接里"
            "重新连接 Google 授权后再读邮件/日历。"
        )
    return value


# 唯一权威 src.common.http_client（backend-five14）。
_client = httpx_client


# ---------------------------------------------------------------- Gmail


class GmailClient:
    """Gmail API v1 的最小客户端：读新邮件、发邮件（都走官方接口）。

    token 顺序：显式传入 > 连接中心 gmail 连接（过期自动 refresh）>
    环境变量 JARVIS_GOOGLE_ACCESS_TOKEN（后备）。``center`` 供测试注入；
    不传时用默认连接中心。
    """

    def __init__(self, token: Optional[str] = None, transport: Any = None, center: Any = None, space_id: Any = None) -> None:
        self._token = _require_token(token, center=center, service_id="gmail", space_id=space_id)
        self._transport = transport

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"}

    def list_messages(
        self, query: str = "", max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """按 Gmail 搜索语法列邮件（默认只看未读：调用方传 ``q=is:unread``）。"""
        if isinstance(max_results, bool) or not isinstance(max_results, int):
            raise ValueError("邮件列表条数不合法")
        with _client(self._transport) as client:
            resp = client.get(
                f"{GMAIL_BASE}/users/me/messages",
                headers=self._headers(),
                params={"q": str(query or "")[:500],
                        "maxResults": max(1, min(max_results, 50))},
            )
        resp.raise_for_status()
        data = resp.json()
        rows = data.get("messages") if isinstance(data, dict) else None
        return [r for r in rows if isinstance(r, dict)] \
            if isinstance(rows, list) else []

    def get_message(self, message_id: str) -> Dict[str, Any]:
        """取一封邮件的头（发件人/主题/日期）与摘要；正文不全文拉取。"""
        mid = str(message_id or "").strip()
        if not mid or any(ord(c) < 32 or ord(c) == 127 for c in mid):
            raise ValueError("邮件编号不合法")
        from urllib.parse import quote

        with _client(self._transport) as client:
            resp = client.get(
                f"{GMAIL_BASE}/users/me/messages/{quote(mid, safe='')}",
                headers=self._headers(),
                params={"format": "metadata", "metadataHeaders": ["From", "Subject", "Date"]},
            )
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, dict):
            data = {}
        payload = data.get("payload")
        raw_headers = payload.get("headers") if isinstance(payload, dict) else None
        headers = {
            str(h.get("name") or "").lower(): str(h.get("value") or "")
            for h in raw_headers if isinstance(h, dict)
        } if isinstance(raw_headers, list) else {}
        return {
            "id": str(data.get("id") or message_id),
            "from": headers.get("from", ""),
            "subject": headers.get("subject", ""),
            "date": headers.get("date", ""),
            "snippet": str(data.get("snippet") or ""),
        }

    def list_recent_unread(self, max_results: int = 10) -> List[Dict[str, Any]]:
        """读新邮件：先列未读，再逐封取头（没配 token 时直接抛未接通）。"""
        return [
            self.get_message(str(item.get("id") or ""))
            for item in self.list_messages("is:unread", max_results=max_results)
            if item.get("id")
        ]

    def send_message(self, to: str, subject: str, body: str) -> Dict[str, Any]:
        """发一封纯文本邮件（RFC 822 → base64url，走官方 ``/messages/send``）。

        字段先过 mail_imap.validate_send_fields 唯一校验权威（单地址、
        无 CRLF 信头注入、主题/正文上限），再用 EmailMessage 序列化
        （非 ASCII 主题 RFC 2047 编码），绝不原始字符串拼信头。
        """
        from email.message import EmailMessage

        from .mail_imap import validate_send_fields

        addr = validate_send_fields(to, subject, body)
        msg = EmailMessage()
        msg["To"] = addr
        msg["Subject"] = str(subject or "")
        msg.set_content(str(body or ""))
        encoded = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
        with _client(self._transport) as client:
            resp = client.post(
                f"{GMAIL_BASE}/users/me/messages/send",
                headers=self._headers(),
                json={"raw": encoded},
            )
        resp.raise_for_status()
        data = resp.json()
        return {"id": str(data.get("id") or "")
                if isinstance(data, dict) else "", "sent": True}


# ---------------------------------------------------------------- 邮件规则


#: 默认进待办规则：主题或发件人命中关键词 → 记一条待办草稿（等确认才建任务）。
#: 规则只“认出来”，不自动执行、不自动回信；回信永远要 Hughes 自己点。
DEFAULT_MAIL_RULES: List[Dict[str, Any]] = [
    {
        "id": "todo-keywords",
        "name": "主题含“待办/请处理”",
        "match_subject_contains": ["待办", "请处理", "待处理", "TODO", "请确认"],
        "match_from_contains": [],
        "action": "task_draft",
    },
    {
        "id": "invoice",
        "name": "发票/付款类",
        "match_subject_contains": ["发票", "付款", "账单", "报销"],
        "match_from_contains": [],
        "action": "task_draft",
    },
]


def apply_mail_rules(
    message: Dict[str, Any],
    rules: Optional[List[Dict[str, Any]]] = None,
) -> Optional[Dict[str, Any]]:
    """把一封邮件按规则转成待办草稿（命中才返回，否则 None）。

    只做“认出来”：草稿标题取自主题，发件人只记名字部分（不记完整地址
    以外的隐私）；不回信、不建任务、不动原邮件（不标已读、不归档——
    批量自动操作不在本轮做，见 docs/connections-routes.md）。
    """
    subject = str(message.get("subject") or "")
    sender = str(message.get("from") or "")
    sender_name = parseaddr(sender)[0] or sender
    for rule in rules if rules is not None else DEFAULT_MAIL_RULES:
        hit_subject = any(
            kw and kw in subject for kw in rule.get("match_subject_contains") or []
        )
        hit_from = any(
            kw and kw in sender for kw in rule.get("match_from_contains") or []
        )
        if hit_subject or hit_from:
            title = subject.strip() or "（无主题邮件）"
            return {
                "title": title,
                "detail": (
                    f"来自 {sender_name} 的邮件（规则：{rule.get('name') or rule.get('id')}）。"
                    f"摘要：{str(message.get('snippet') or '')[:200]}"
                ),
                "external_ref": f"gmail:{message.get('id') or ''}",
                "from_label": sender_name,
                "rule_id": str(rule.get("id") or ""),
            }
    return None


# ---------------------------------------------------------------- Google 日历


class GoogleCalendarClient:
    """Google Calendar API v3 的最小客户端：读/建/改/删日程（官方接口）。"""

    def __init__(
        self,
        token: Optional[str] = None,
        calendar_id: Optional[str] = None,
        transport: Any = None,
        center: Any = None,
        space_id: Any = None,
    ) -> None:
        # E11：center 供测试注入撤销标志；不传时 _require_token 用默认
        # 连接中心查撤销标志（日历与 Gmail 共用同一 Google token）。
        self._token = _require_token(token, center=center, space_id=space_id)
        self._calendar_id = (calendar_id or google_calendar_id()).strip() or "primary"
        self._transport = transport

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"}

    def _base(self) -> str:
        from urllib.parse import quote

        return f"{CALENDAR_BASE}/calendars/{quote(self._calendar_id, safe='')}"

    @staticmethod
    def _event_out(data: Dict[str, Any]) -> Dict[str, Any]:
        start = (data.get("start") or {}).get("dateTime") or (data.get("start") or {}).get("date") or ""
        end = (data.get("end") or {}).get("dateTime") or (data.get("end") or {}).get("date") or ""
        location = str(data.get("location") or "")
        description = str(data.get("description") or "")
        meet_url = ""
        for point in (data.get("conferenceData") or {}).get("entryPoints") or []:
            if str(point.get("entryPointType") or "") == "video":
                meet_url = str(point.get("uri") or "")
                break
        return {
            "id": str(data.get("id") or ""),
            "title": str(data.get("summary") or ""),
            "start": start,
            "end": end,
            "location": location,
            "description": description,
            "meet_url": meet_url or _find_meet_url(location + "\n" + description),
            "html_link": str(data.get("htmlLink") or ""),
        }

    def list_events(
        self, time_min: str = "", time_max: str = "", max_results: int = 20
    ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {
            "singleEvents": "true",
            "orderBy": "startTime",
            "maxResults": max(1, min(max_results, 50)),
        }
        if time_min:
            params["timeMin"] = time_min
        if time_max:
            params["timeMax"] = time_max
        with _client(self._transport) as client:
            resp = client.get(f"{self._base()}/events", headers=self._headers(), params=params)
        resp.raise_for_status()
        return [self._event_out(item) for item in resp.json().get("items") or []]

    def create_event(
        self,
        title: str,
        start: str,
        end: str = "",
        location: str = "",
        description: str = "",
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            "summary": title,
            "start": {"dateTime": start},
            "location": location,
            "description": description,
        }
        if end:
            body["end"] = {"dateTime": end}
        with _client(self._transport) as client:
            resp = client.post(f"{self._base()}/events", headers=self._headers(), json=body)
        resp.raise_for_status()
        return self._event_out(resp.json())

    def update_event(self, event_id: str, **fields: Any) -> Dict[str, Any]:
        """改期/改标题：只传要改的字段（start/end/summary/location/description）。"""
        mapping = {
            "title": "summary",
            "summary": "summary",
            "location": "location",
            "description": "description",
        }
        body: Dict[str, Any] = {}
        for key, value in fields.items():
            if key in ("start", "end"):
                body[key] = {"dateTime": value}
            elif key in mapping:
                body[mapping[key]] = value
        with _client(self._transport) as client:
            resp = client.patch(
                f"{self._base()}/events/{quote_segment(event_id)}", headers=self._headers(), json=body
            )
        resp.raise_for_status()
        return self._event_out(resp.json())

    def delete_event(self, event_id: str) -> bool:
        with _client(self._transport) as client:
            resp = client.delete(
                f"{self._base()}/events/{quote_segment(event_id)}", headers=self._headers()
            )
        if resp.status_code == 404:
            return False
        resp.raise_for_status()
        return True

    def import_to_local(self, store: Any, time_min: str = "", time_max: str = "") -> int:
        """把 Google 日历上的日程同步进本机日历（写 ``source=google-calendar``）。

        同步是“拉取快照”：按 Google 事件 id 去重（uid 字段），已有的不重复写。
        本机改的不回写 Google（回写要另做双向同步，本轮只做单向拉取，
        见 docs/connections-routes.md）。
        """
        from datetime import timezone

        count = 0
        for event in self.list_events(time_min=time_min, time_max=time_max, max_results=50):
            uid = f"google:{event['id']}"
            existing = [e for e in store.list() if e.uid == uid]
            if existing:
                continue
            start_raw = event["start"]
            try:
                start = parse_iso_datetime(start_raw)
            except ValueError:
                continue
            if start.tzinfo is None:
                start = start.replace(tzinfo=timezone.utc)
            end = None
            if event["end"]:
                try:
                    end = parse_iso_datetime(event["end"])
                    if end.tzinfo is None:
                        end = end.replace(tzinfo=timezone.utc)
                except ValueError:
                    end = None
            store.create(
                title=event["title"] or "（无标题）",
                start=start,
                end=end,
                location=event["location"],
                description=event["description"],
                source="google-calendar",
                uid=uid,
                account_id="",
            )
            count += 1
        return count


def _find_meet_url(text: str) -> str:
    """从地点/备注里抠 Meet 链接（``meet.google.com/xxx-yyyy-zzz``）。"""
    import re

    match = re.search(r"https?://meet\.google\.com/[a-z0-9\-]+", text or "")
    return match.group(0) if match else ""
