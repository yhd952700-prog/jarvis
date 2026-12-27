"""视频会议 HTTP 面（A3 集成与会议组，默认 Google Meet）。

会议从日历来：本机日历（``/v1/calendar`` 同库）+ Google 日历
（``/v1/meetings/google``，没配 Google 账号时 409、不编会议）。

会前带他进会：``GET /v1/meetings/upcoming`` 给提醒 + 进会入口数据
（时间、Meet 链接、议程=日程备注）；提醒 tick 仍走既有的
``/v1/calendar/due``。

会中 Bot 参与——**先核实平台允不允许，再动手**：
Google Meet 没有官方 Bot 进会聊天的接口，Teams/Zoom 的 Bot 也要
另走各自的官方 Bot 框架注册、且不能假装“进了会聊天”。所以本模块
**没有“Bot 进会”这个能力**：不伪造“我进了会”的记录、不伪造
会中发言。替代路：会后按 Hughes 给的记录/纪要整理决策、落跟进任务
（``POST /v1/meetings/{id}/wrap-up``），跟进任务是真实的小队任务。

平台限制说明见 ``docs/meeting-platform-limits.md``，
``GET /v1/meetings/platforms`` 返回同一份口径的机器版。

Dual-engine split (125th A): the meeting-link platform
*judgement* (Meet over Teams over Zoom priority regardless
of position in the event text, empty platform when no link
is found, join-hint variant selection, batch counts) lives
ONLY in the TS core ``sidecar/src/meeting-link.ts`` (IPC
``meetings.link``, global_legacy envelope, fail-closed).
This module is a thin adapter: regex extraction stays here,
typed facts (per-event meet/teams/zoom hit booleans) cross
IPC, and the meeting URL is refilled locally by the chosen
platform. Location, description and meeting URLs never
cross IPC. Core unavailable raises; no meeting link verdict
is fabricated.
"""

from __future__ import annotations

import re
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.common.microsoft_value import (
    ms_clean_url, ms_followups_or_raise, ms_id_or_none,
    ms_id_or_raise, ms_link_text, ms_path_or_raise,
    ms_str_list_or_raise, ms_text_or_raise, ms_wrapup_row_clean)
from src.common.note_value import (
    MAX_MEETING_NOTES_CHARS, note_or_none)
from src.common.sqlite_store import SqlitePathConnectMixin
from src.calendar_ledger.calendar_store import CalendarStore

router = APIRouter(prefix="/v1/meetings", tags=["meetings"])

_MEET_RE = re.compile(r"https?://meet\.google\.com/[a-z0-9\-]+", re.IGNORECASE)
_TEAMS_RE = re.compile(r"https?://teams\.microsoft\.com/[^\s\"']+", re.IGNORECASE)
_ZOOM_RE = re.compile(r"https?://(?:[a-z0-9\-]+\.)?zoom\.us/j/[^\s\"']+", re.IGNORECASE)


def _calendar_store() -> CalendarStore:
    return CalendarStore()


def _visible_accounts(context: AccountContext) -> list:
    ids = list(context.subtree)
    if context.is_root:
        ids.append("")
    return ids


_LINK_PATTERNS = (
    (_MEET_RE, "meet"),
    (_TEAMS_RE, "teams"),
    (_ZOOM_RE, "zoom"),
)

_JOIN_HINTS = {
    "open": "点 meeting_url 进会（浏览器或 Meet 应用打开）。",
    "missing": "这条日程里没有会议链接：进会链接请找会议组织者要，Jarvis 不编链接。",
}


def _extract_links(location: Any, description: Any) -> dict[str, str]:
    """正则提取（留 Python）：每平台首个命中 URL 或空串，不做优先判定。"""
    text = ms_link_text(location, description)
    found: dict[str, str] = {}
    for pattern, platform in _LINK_PATTERNS:
        match = pattern.search(text)
        found[platform] = ms_clean_url(match.group(0)) if match else ""
    return found


def _link_plan(pairs: list[Any]) -> list[Any]:
    """批量链接判定：唯一权威 TS 核（125A），一次 IPC 判整批。

    Python 只抽 typed facts（逐事件 meet/teams/zoom 命中布尔），
    平台优先序/空平台/join_hint 变体全归 TS；URL 按 TS 选定的
    平台本地回填，原文与 URL 不过 IPC。核心不可用抛错
    fail-closed，不编造链接结论。
    """
    from src.dual_engine.meeting_link import GLOBAL_SPACE, judge

    extracted = [_extract_links(location, description)
                 for location, description in pairs]
    plan = judge(
        "resolve",
        GLOBAL_SPACE,
        {
            "event_facts": [
                {
                    "meet": bool(found["meet"]),
                    "teams": bool(found["teams"]),
                    "zoom": bool(found["zoom"]),
                }
                for found in extracted
            ],
        },
    )
    out = []
    for found, entry in zip(extracted, plan["entries"], strict=True):
        platform = entry["platform"]
        out.append((
            {"url": found[platform] if platform else "",
             "platform": platform},
            entry["join_hint"],
        ))
    return out


def _meeting_url(location: str, description: str) -> dict[str, str]:
    """从地点/备注里抠会议链接，并认出是哪个平台（抠不到就是空串，不编）。"""
    return _link_plan([(location, description)])[0][0]


def _outs(events: list[Any], *, join: bool) -> list[dict[str, Any]]:
    links = _link_plan(
        [(event.location, event.description) for event in events])
    out: list[dict[str, Any]] = []
    for event, (link, join_hint) in zip(events, links, strict=True):
        row: dict[str, Any] = {
            "id": event.id,
            "title": event.title,
            "start": event.start.isoformat(),
            "end": event.end.isoformat() if event.end else None,
            "location": event.location,
            "description": event.description,
            "source": event.source,
            "meeting_url": link["url"],
            "meeting_platform": link["platform"],
            "bot_attended": False,
            "bot_note": "Bot 不进会：Meet 没有官方 Bot 进会聊天的接口，会后按记录整理决策。",
        }
        if join:
            row["agenda"] = event.description or ""
            row["join_hint"] = _JOIN_HINTS[join_hint]
        out.append(row)
    return out


def _event_outs(events: list[Any]) -> list[dict[str, Any]]:
    return _outs(events, join=False)


def _event_out(event: Any) -> dict[str, Any]:
    return _event_outs([event])[0]


def _join_infos(events: list[Any]) -> list[dict[str, Any]]:
    return _outs(events, join=True)


def _join_info(event: Any) -> dict[str, Any]:
    """会前进会入口数据：时间、链接、议程（议程就是日程备注，不编）。"""
    return _join_infos([event])[0]


# ---------------------------------------------------------------- 会议平台限制（与 docs/meeting-platform-limits.md 同口径）

PLATFORM_LIMITS: List[Dict[str, Any]] = [
    {
        "platform": "meet",
        "display_name": "Google Meet",
        "bot_can_join_chat": False,
        "why": (
            "Google Meet 没有官方 Bot 进会聊天的接口：没有“让机器人进会、"
            "在会里发言/听会”的公开 API。有的只是日历上的会议链接"
            "（Calendar API 可读）和会后录制/转录（需另开录制，且要参会人同意）。"
        ),
        "what_we_do": [
            "会前：从日历读会议，给提醒、进会链接、议程。",
            "会后：按 Hughes 给的记录/纪要整理决策、落跟进任务。",
        ],
        "alternative": "会后整理（本模块已做）；实时转录要另接 Meet 录制 + 转录服务，本轮不做。",
    },
    {
        "platform": "teams",
        "display_name": "Microsoft Teams",
        "bot_can_join_chat": False,
        "why": (
            "Teams 有官方 Bot 框架（Bot Framework），但那是“在 Teams 里"
            "加一个机器人应用、走企业租户注册与管理员审批”，不是“随便一个"
            "Bot 就能进任意会议聊天”。Hughes 的 Teams 租户、管理员审批"
            "都没走过，本轮不假装接通。"
        ),
        "what_we_do": ["会前：日程里的 Teams 链接能识别、能给进会入口。"],
        "alternative": "以后要走：企业租户注册 Teams Bot 应用 + 管理员审批 + 会议策略放行。",
    },
    {
        "platform": "zoom",
        "display_name": "Zoom",
        "bot_can_join_chat": False,
        "why": (
            "Zoom 有官方 Meeting SDK / Bot 方案，但同样要开发者账号、"
            "应用审核与会议主持人放行，且录制/转录要参会人知情同意。"
            "本轮没注册、没审核，不假装接通。"
        ),
        "what_we_do": ["会前：日程里的 Zoom 链接能识别、能给进会入口。"],
        "alternative": "以后要走：Zoom 开发者账号注册应用、过审、主持人放行后接 Meeting SDK。",
    },
]


# ---------------------------------------------------------------- 会后整理存储


def _wrapups_path() -> str:
    from src.common.data_paths import resolve_store_path

    repo_root = Path(__file__).resolve().parents[2]
    return resolve_store_path(
        "meeting_wrapups.db",
        repo_root / "data" / "meeting_wrapups.db",
        env_var="JARVIS_MEETING_WRAPUPS_DB",
    )


class WrapupStore(SqlitePathConnectMixin):
    """会后整理记录库（本机 SQLite，不落仓库）。"""

    def __init__(self, path: Optional[str] = None) -> None:
        self.path = ms_path_or_raise(path) if path is not None else _wrapups_path()
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._connect() as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS meeting_wrapups (
                    event_id TEXT PRIMARY KEY, title TEXT NOT NULL,
                    decisions TEXT NOT NULL DEFAULT '[]',
                    follow_ups TEXT NOT NULL DEFAULT '[]',
                    task_ids TEXT NOT NULL DEFAULT '[]',
                    notes TEXT NOT NULL DEFAULT '',
                    account_id TEXT NOT NULL DEFAULT '',
                    bot_attended INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL, updated_at REAL NOT NULL)"""
            )

    def save(
        self,
        event_id: str,
        *,
        title: str,
        decisions: List[str],
        follow_ups: List[Dict[str, Any]],
        task_ids: List[str],
        notes: str,
        account_id: str,
    ) -> Dict[str, Any]:
        import json

        event_id = ms_id_or_raise(event_id)
        title = ms_text_or_raise(title, "title", allow_empty=True)
        decisions = ms_str_list_or_raise(decisions, "decisions")
        follow_ups = ms_followups_or_raise(follow_ups)
        task_ids = ms_str_list_or_raise(task_ids, "task_ids")
        account_id = ms_text_or_raise(
            account_id, "account_id", limit=500, allow_empty=True)
        clean_notes = note_or_none(notes, MAX_MEETING_NOTES_CHARS)
        if clean_notes is None:
            raise ValueError(
                f"会议纪要备注无效（上限 {MAX_MEETING_NOTES_CHARS} 字符）")
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO meeting_wrapups(event_id, title, decisions,"
                " follow_ups, task_ids, notes, account_id, bot_attended,"
                " created_at, updated_at) VALUES(?,?,?,?,?,?,?,0,?,?)"
                " ON CONFLICT(event_id) DO UPDATE SET title=excluded.title,"
                " decisions=excluded.decisions, follow_ups=excluded.follow_ups,"
                " task_ids=excluded.task_ids, notes=excluded.notes,"
                " updated_at=excluded.updated_at",
                (
                    event_id, title, json.dumps(decisions, ensure_ascii=False),
                    json.dumps(follow_ups, ensure_ascii=False),
                    json.dumps(task_ids), clean_notes, account_id, now, now,
                ),
            )
        return self.get(event_id) or {"event_id": event_id}

    def get(self, event_id: str) -> Optional[Dict[str, Any]]:
        import json

        event_id = ms_id_or_none(event_id)
        if event_id is None:
            return None

        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM meeting_wrapups WHERE event_id = ?", (event_id,)
            ).fetchone()
        if row is None:
            return None
        data = dict(row)
        for key in ("decisions", "follow_ups", "task_ids"):
            try:
                data[key] = json.loads(data[key] or "[]")
            except ValueError:
                data[key] = []
        return ms_wrapup_row_clean(data)


def _wrapup_store() -> WrapupStore:
    return WrapupStore()


# ---------------------------------------------------------------- 端点


@router.get("/platforms")
def list_platforms() -> Dict[str, Any]:
    """会议平台限制（机器版，与 docs/meeting-platform-limits.md 同口径）。"""
    return {"platforms": PLATFORM_LIMITS}


@router.get("")
def list_meetings(
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """会议从日历来：本机日历里的日程（含 Meet/Teams/Zoom 链接识别）。"""
    events = _calendar_store().list(
        start=start, end=end, account_ids=_visible_accounts(context)
    )
    return {"meetings": _event_outs(events), "count": len(events)}


@router.get("/upcoming")
def upcoming_meetings(
    within_minutes: int = Query(default=60, ge=1, le=1440),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """会前进会入口：未来 N 分钟内开始的会议（时间、链接、议程）。"""
    events = _calendar_store().due_events(
        within_minutes=within_minutes, account_ids=_visible_accounts(context)
    )
    return {"meetings": _join_infos(events), "count": len(events)}


@router.get("/google")
def google_meetings(
    time_min: str = "",
    time_max: str = "",
    space_id: Optional[str] = Query(default=None, max_length=200),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """Google 日历上的会议（含 Meet 链接）。没配 Google 账号时 409，不编会议。

    Space 门与 connections 日历面同一口径（backend-five10）：带
    space_id 服务端验 membership（非成员中性 404），成员省略只见
    global 条目，绑 Space 的中心条目不得经本面旁路借用。
    """
    from src.integrations.google_workspace import GoogleCalendarClient, GoogleWorkspaceNotConfiguredError
    from .space_guard import effective_space_scope

    eff_space = effective_space_scope(context, space_id)
    try:
        client = GoogleCalendarClient(space_id=eff_space)
    except GoogleWorkspaceNotConfiguredError as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": "not_configured", "message": str(exc)},
        ) from exc
    try:
        events = client.list_events(time_min=time_min, time_max=time_max)
    except Exception as exc:  # noqa: BLE001 - 上游错误如实转 502
        raise HTTPException(status_code=502, detail=f"Google 日历读取失败：{exc}") from exc
    return {
        "meetings": [
            {**e, "bot_attended": False,
             "bot_note": "Bot 不进会：Meet 没有官方 Bot 进会聊天的接口，会后按记录整理决策。"}
            for e in events
        ],
        "count": len(events),
        "source": "google-calendar",
    }


@router.get("/{event_id}")
def get_meeting(
    event_id: str,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """一条会议 + 会前进会入口数据（时间、链接、议程）。"""
    event = _calendar_store().get(event_id)
    if event is None or event.account_id not in _visible_accounts(context):
        raise HTTPException(status_code=404, detail="没有这场会议")
    return _join_info(event)


class FollowUpIn(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    assignee: str = Field(default="", max_length=100)


class WrapUpIn(BaseModel):
    decisions: List[str] = Field(default_factory=list, max_length=50)
    follow_ups: List[FollowUpIn] = Field(default_factory=list, max_length=50)
    notes: str = Field(default="", max_length=5000)


@router.post("/{event_id}/wrap-up", status_code=201)
def wrap_up_meeting(
    event_id: str,
    body: WrapUpIn,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """会后整理：Hughes 给的决策 + 跟进任务（跟进任务是真实的小队任务）。

    ``bot_attended`` 恒为 False：Bot 没进会，整理依据是 Hughes 这次
    提交的记录/纪要，不是会里听来的——绝不伪造“我进了会”。
    """
    event = _calendar_store().get(event_id)
    if event is None or event.account_id not in _visible_accounts(context):
        raise HTTPException(status_code=404, detail="没有这场会议")
    from src.team.store import SquadTaskStore

    team = SquadTaskStore()
    task_ids: List[str] = []
    follow_ups: List[Dict[str, Any]] = []
    for item in body.follow_ups:
        title = item.title.strip()
        assignee = item.assignee.strip()
        label = f"[跟进] {title}" + (f"（负责人：{assignee}）" if assignee else "")
        task = team.create_task(label, context.principal)
        task_ids.append(str(task.get("task_id") or ""))
        follow_ups.append({"title": title, "assignee": assignee, "task_id": task_ids[-1]})
    decisions = [d.strip() for d in body.decisions if d.strip()]
    saved = _wrapup_store().save(
        event_id,
        title=event.title,
        decisions=decisions,
        follow_ups=follow_ups,
        task_ids=task_ids,
        notes=body.notes.strip(),
        account_id=context.principal,
    )
    return {
        **saved,
        "bot_attended": False,
        "bot_note": "Bot 没进会：这份整理依据是你这次提交的记录/纪要，不是会里听来的。",
    }


@router.get("/{event_id}/wrap-up")
def get_wrap_up(
    event_id: str,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """取一场的会后整理；还没整理过时 404 + 老实说明（不编一份）。"""
    event = _calendar_store().get(event_id)
    if event is None or event.account_id not in _visible_accounts(context):
        raise HTTPException(status_code=404, detail="没有这场会议")
    saved = _wrapup_store().get(event_id)
    if saved is None:
        raise HTTPException(
            status_code=404,
            detail="这场会还没整理过：会后把记录/纪要发给 Jarvis 再整理。",
        )
    return saved
