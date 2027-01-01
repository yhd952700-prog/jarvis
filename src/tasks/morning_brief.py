"""S3-2 试点 Bot「晨间简报」：四源一页简报（邮箱 / 日历 / 热点 / 今日待办）。

与 U4 的 ``src.tasks.briefing.build_morning_briefing`` 是两件不同的东西：
U4 简报汇总的是例程结果 / 提醒 / 日程 / 待审批；本模块按第三季定版
第六节试点 Bot 的口径，汇总**邮箱、热点**这两源 U4 没有的信号，加上
日历与今日待办，落成正式 Bot「晨间简报」的每日一页。

铁律（与全仓降级口径一致）：

* 每节独立降级：某个源读不到就在那一节如实写明（未接通 / 没开 /
  读不到），绝不编造内容，绝不因为一处坏了整份不发。
* 邮箱未接通（Gmail 没配 token）只走未接通路径：写「邮箱未接通」，
  不拉邮件、不编未读数。
* 热点只走 ``src.ai.web_research`` 的只读检索；开关没开时如实标注。
* 绝不接入独立站询盘（第三季停放冻结）；绝不发任何真实邮件/消息——
  投递只写机主默认聊天会话（``routines.notify_chat`` 既有链路）。

衔接方式（为什么不用例程动作分发）：SIG 线正在 ``routines.py`` 落
``agent_goal`` 动作，本线不碰它的动作分发。本模块走既有
``LocalScheduler`` 本地任务链（与情报周报 / 邮件轮询同一先例）：
``register_morning_brief_jobs`` 注册处理器、``seed_morning_brief_jobs``
预约下一次，处理器跑完按日自续排；``local_handlers.register_local_jobs``
里只有一处加法衔接（失败隔离，导入失败不拖垮启动）。

留痕：每次生成写一条运行记录（各源状态 / 耗时 / 成功失败）到存档目录
的 ``runs.jsonl``；简报正文按日存 ``YYYY-MM-DD.md`` 可回看；生成失败
不静默——记失败记录，并往聊天留一句人话说明。
"""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from datetime import time as dtime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from zoneinfo import ZoneInfo

from src.common.engines import data_dir
from src.common.env_parse import env_hour
from src.tasks.job_blocking import run_job_blocking
from src.tasks.reminder_time import daily_job_key, register_daily_job, seed_daily_job
from src.tasks.briefing import BRIEFING_TIMEZONE
from src.tasks.dated_archive import DatedArchive

logger = logging.getLogger("jarvis.tasks.morning_brief")

#: 本地排程器作业名（local_handlers 注册；与情报周报同一命名先例）。
MORNING_BRIEF_JOB = "jarvis.morning_brief.daily"
MORNING_BRIEF_KEY_PREFIX = "jarvis.morning_brief.daily"

#: 简报存档目录覆盖变量；默认 data/morning_briefs。
ARCHIVE_DIR_ENV = "JARVIS_MORNING_BRIEF_DIR"
#: 每日生成时刻（本地时区整点）覆盖变量；默认早上 8 点。
BRIEF_HOUR_ENV = "JARVIS_MORNING_BRIEF_HOUR"
DEFAULT_BRIEF_HOUR = 8

#: 热点检索词（只读检索；web_research 会自己提炼关键词）。
HOT_TOPICS_QUERY = "今日热点新闻"

_WEEKDAYS = "一二三四五六日"

STATUS_OK = "ok"
STATUS_DEGRADED = "degraded"
STATUS_ERROR = "error"


@dataclass
class BriefSection:
    """简报的一节：来源、状态与正文行，全是真实读数或如实降级说明。"""

    key: str
    title: str
    source: str
    status: str
    lines: List[str] = field(default_factory=list)
    elapsed_ms: int = 0
    detail: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "title": self.title,
            "source": self.source,
            "status": self.status,
            "elapsed_ms": self.elapsed_ms,
            "detail": self.detail,
        }


@dataclass
class DailyBrief:
    """一份生成完毕的晨间简报：正文 + 结构化运行信息。"""

    date: str
    generated_at: str
    text: str
    sections: List[BriefSection]
    elapsed_ms: int

    def sources_status(self) -> Dict[str, Dict[str, Any]]:
        return {section.key: section.as_dict() for section in self.sections}


# ==================== 四源采集（每节独立降级，绝不编造） ====================
# 判定唯一权威在 TS 核心（sidecar/src/daily-brief-judgement.ts，IPC
# brief.daily）：邮箱未接通门/未读前5与溢出、日历空日、热点开关门/
# 无来源降级/前5、待办标题剥离与双源错误优先级/空兜底、四节组装序。
# 本模块只做薄适配：采 typed facts（真值/错误 outcome/计数/标题探针/
# 行索引）进 IPC，原文（发件人/主题/摘要/日程/热点/待办/错误）不进
# IPC、本地回填；核心不可用 fail-closed，绝不本地猜判定。


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import daily_brief_judgement as contract

    return contract.judge(method, params)


def _elapsed(section: BriefSection, started: float) -> BriefSection:
    section.elapsed_ms = int((time.monotonic() - started) * 1000)
    return section


def _email_section(
    *,
    status_fn: Callable[[], Dict[str, Any]],
    unread_lister: Optional[Callable[[int], List[Dict[str, Any]]]],
) -> BriefSection:
    started = time.monotonic()
    section = BriefSection(
        key="email", title="邮箱", source="Gmail", status=STATUS_OK
    )
    try:
        status = status_fn()
    except Exception as exc:  # noqa: BLE001 - 状态都读不到，如实写
        verdict = _judge("email_gate",
                         {"status_error": True, "connected": False})
        section.status = verdict["status"]
        section.detail = f"{type(exc).__name__}: {exc}"
        section.lines = ["邮箱：暂时读不到接入状态，本节跳过。"]
        return _elapsed(section, started)
    verdict = _judge("email_gate", {
        "status_error": False,
        "connected": bool(status.get("connected")),
    })
    if verdict["action"] == "not_connected":
        # 未接通路径：只写未接通，绝不拉邮件、绝不编未读数。
        section.status = verdict["status"]
        section.detail = verdict["detail"]
        section.lines = [
            "邮箱未接通：还没接上 Gmail，这一节没有内容可汇总"
            "——不是没有新邮件，是邮箱还没接通。",
            f"接通入口：{status.get('config_entry') or '设置 → 邮件接入'}。",
        ]
        return _elapsed(section, started)
    lister = unread_lister
    if lister is None:
        from src.integrations.google_workspace import GmailClient

        lister = GmailClient().list_recent_unread
    try:
        messages = lister(10)
    except Exception as exc:  # noqa: BLE001 - 接通了但读失败，如实降级
        verdict = _judge("email_messages",
                         {"fetch_error": True, "count": 0})
        section.status = verdict["status"]
        section.detail = f"{type(exc).__name__}: {exc}"
        section.lines = ["邮箱：暂时读不到未读邮件（读取失败），本节跳过。"]
        return _elapsed(section, started)
    messages = list(messages or [])
    verdict = _judge("email_messages",
                     {"fetch_error": False, "count": len(messages)})
    section.status = verdict["status"]
    if verdict["action"] == "empty":
        section.lines = ["未读邮件 0 封，邮箱是干净的。"]
    else:
        section.lines = [f"未读邮件 {len(messages)} 封，重要的先看："]
        for index in verdict["selected"]:
            message = messages[index]
            sender = str(message.get("from") or "未知发件人")
            subject = str(message.get("subject") or "（无主题）")
            snippet = str(message.get("snippet") or "").strip()
            line = f"· {sender}：{subject}"
            if snippet:
                line += f"——{snippet[:60]}"
            section.lines.append(line)
        if verdict["overflow"]:
            section.lines.append(
                f"· 其余 {verdict['overflow']} 封未读，打开邮箱看全文。")
    return _elapsed(section, started)


def _calendar_section(
    owner: str, today, tz: ZoneInfo, store: Any
) -> BriefSection:
    started = time.monotonic()
    section = BriefSection(
        key="calendar", title="日历", source="日历台账", status=STATUS_OK
    )
    try:
        start = datetime.combine(today, dtime.min, tzinfo=tz)
        events = store.list(
            start=start, end=start + timedelta(days=1), account_ids=[owner]
        )
    except Exception as exc:  # noqa: BLE001
        verdict = _judge("calendar", {"error": True, "count": 0})
        section.status = verdict["status"]
        section.detail = f"{type(exc).__name__}: {exc}"
        section.lines = ["日程：暂时读不到（日历台账读取失败），本节跳过。"]
        return _elapsed(section, started)
    items = [
        f"· {event.start.astimezone(tz).strftime('%H:%M')} {event.title}"
        for event in (events or [])
    ]
    verdict = _judge("calendar", {"error": False, "count": len(items)})
    section.status = verdict["status"]
    section.lines = (
        ["今天没有日程。"] if verdict["action"] == "empty"
        else [items[index] for index in verdict["selected"]]
    )
    return _elapsed(section, started)


def _hot_section(
    *,
    enabled_fn: Callable[[], bool],
    search_fn: Callable[..., Any],
) -> BriefSection:
    started = time.monotonic()
    section = BriefSection(
        key="hot", title="热点", source="联网只读检索", status=STATUS_OK
    )
    try:
        is_enabled = bool(enabled_fn())
    except Exception as exc:  # noqa: BLE001
        verdict = _judge("hot_gate",
                         {"enabled_error": True, "enabled": False})
        section.status = verdict["status"]
        section.detail = f"{type(exc).__name__}: {exc}"
        section.lines = ["热点：暂时读不到检索开关状态，本节跳过。"]
        return _elapsed(section, started)
    verdict = _judge("hot_gate",
                     {"enabled_error": False, "enabled": is_enabled})
    if verdict["action"] == "disabled":
        section.status = verdict["status"]
        section.detail = verdict["detail"]
        section.lines = [
            "热点检索没开：联网检索开关是关着的，这一节今天没有内容"
            "——不是没有热点，是还没打开检索。想看热点，去设置里打开联网检索。"
        ]
        return _elapsed(section, started)
    try:
        report = search_fn(HOT_TOPICS_QUERY, limit=5)
    except Exception as exc:  # noqa: BLE001 - search 本应不抛错，兜底如实写
        verdict = _judge("hot_report", {
            "search_error": True, "ok": False, "count": 0})
        section.status = verdict["status"]
        section.detail = f"{type(exc).__name__}: {exc}"
        section.lines = ["热点：检索出了问题，这一节今天没有内容。"]
        return _elapsed(section, started)
    sources = list(getattr(report, "sources", []) or [])
    verdict = _judge("hot_report", {
        "search_error": False,
        "ok": bool(getattr(report, "ok", False)),
        "count": len(sources),
    })
    section.status = verdict["status"]
    if verdict["action"] == "no_sources":
        section.detail = str(getattr(report, "error", "") or "no_sources")
        section.lines = [
            "热点：这一轮检索没有拿到可用来源"
            f"（{section.detail}），本节如实留空，不编热点。"
        ]
        return _elapsed(section, started)
    section.lines = [
        f"· {sources[index].title}（{sources[index].site}）"
        if getattr(sources[index], "site", "")
        else f"· {sources[index].title}"
        for index in verdict["selected"]
    ]
    return _elapsed(section, started)


def _todos_section(
    owner: str,
    today,
    now_local: datetime,
    *,
    routine_store: Any,
    reminder_store: Any,
) -> BriefSection:
    """今日待办：例程今日项走 daily_digest 现算口径（不改其行为），
    提醒走 U4 简报同一现算口径（``briefing._reminder_section``）。
    标题剥离/错误优先级/空兜底判定在 TS 核心。"""
    started = time.monotonic()
    section = BriefSection(
        key="todos", title="今日待办", source="例程台账 + 提醒", status=STATUS_OK
    )
    digest_lines: list[str] = []
    digest_error: Exception | None = None
    digest_title_first = False
    try:
        from src.tasks.routines import build_daily_digest_text

        digest = build_daily_digest_text(routine_store, owner)
        digest_lines = [
            line for line in str(digest).splitlines() if line.strip()
        ]
        # daily_digest 自带标题行「今天的待办汇总：」，简报里只留正文。
        digest_title_first = bool(
            digest_lines and digest_lines[0].startswith("今天的待办汇总"))
    except Exception as exc:  # noqa: BLE001
        digest_error = exc
        digest_lines = []
    reminder_lines: list[str] = []
    reminder_error: Exception | None = None
    try:
        # 159 批删 briefing._reminder_section 时漏改本调用方（基线待办
        # 节恒报提醒读不到）；现改走 _reminder_facts + 159 TS 核心
        # reminder 选取判定，渲染口径与旧 _reminder_section 逐字一致：
        # store 读失败只回错误行（节状态不降级），有选中才拼今日提醒行。
        from src.dual_engine import morning_briefing_judgement as _mb
        from src.tasks.briefing import _reminder_facts

        facts, items = _reminder_facts(owner, today, reminder_store)
        if facts["reminders_error"]:
            reminder_lines.append("提醒：暂时读不到（提醒库读取失败）。")
        else:
            selected = _mb.judge("briefing", {
                "weekday": today.weekday(),
                "routines_error": True, "routines": [],
                "reminders_error": False,
                "reminders": facts["reminders"],
                "calendar_error": True, "calendar_count": 0,
                "approvals_error": True,
                "approvals_count_truthy": False,
                "approvals_titles_truthy": False,
            })["reminder_selected"]
            if selected:
                reminder_lines.append(
                    "今日提醒：" + "；".join(items[i] for i in selected))
    except Exception as exc:  # noqa: BLE001
        reminder_error = exc
    verdict = _judge("todos", {
        "digest_error": digest_error is not None,
        "digest_count": len(digest_lines),
        "digest_title_first": digest_title_first,
        "reminder_error": reminder_error is not None,
        "reminder_count": len(reminder_lines),
    })
    section.status = verdict["status"]
    errors = {"digest": digest_error, "reminder": reminder_error}
    chosen = errors.get(verdict["detail_source"] or "")
    if chosen is not None:
        section.detail = f"{type(chosen).__name__}: {chosen}"
    lines: list[str] = []
    for step in verdict["plan"]:
        kind = step["kind"]
        if kind == "digest":
            lines.append(digest_lines[step["index"]])
        elif kind == "reminder":
            lines.append(reminder_lines[step["index"]])
        elif kind == "digest_error":
            lines.append("待办：例程台账暂时读不到，待办部分跳过。")
        elif kind == "reminder_error":
            lines.append("提醒：暂时读不到（提醒库读取失败）。")
        else:  # empty
            lines.append("今天没有待办。")
    section.lines = lines
    return _elapsed(section, started)


# ==================== 聚合 ====================


def build_daily_brief(
    owner_account_id: str,
    *,
    now: Optional[datetime] = None,
    tz_name: str = BRIEFING_TIMEZONE,
    mailbox_status_fn: Optional[Callable[[], Dict[str, Any]]] = None,
    unread_lister: Optional[Callable[[int], List[Dict[str, Any]]]] = None,
    calendar_store: Any = None,
    research_enabled_fn: Optional[Callable[[], bool]] = None,
    research_search_fn: Optional[Callable[..., Any]] = None,
    routine_store: Any = None,
    reminder_store: Any = None,
) -> DailyBrief:
    """生成一份四源晨间简报。数据源全部可注入，缺省走真实存储。

    每节独立降级：本函数不因某个源坏掉而抛错；读不到的源以「节缺失
    说明」呈现。抛错只可能来自注入对象构造失败等聚合外问题，由
    :func:`run_morning_brief` 兜底记失败并通知。
    """
    started = time.monotonic()
    tz = ZoneInfo(tz_name)
    moment = (now or datetime.now(timezone.utc)).astimezone(tz)
    today = moment.date()
    owner = str(owner_account_id or "")

    if mailbox_status_fn is None:
        from src.ai.email_rules import mailbox_status

        mailbox_status_fn = mailbox_status
    if calendar_store is None:
        from src.calendar_ledger.calendar_store import CalendarStore

        calendar_store = CalendarStore()
    if research_enabled_fn is None or research_search_fn is None:
        from src.ai import web_research

        if research_enabled_fn is None:
            research_enabled_fn = web_research.enabled
        if research_search_fn is None:
            research_search_fn = web_research.search
    if routine_store is None:
        from src.tasks.routines import get_routine_store

        routine_store = get_routine_store()
    if reminder_store is None:
        from src.tasks.reminders import ReminderStore

        reminder_store = ReminderStore()

    sections = [
        _email_section(status_fn=mailbox_status_fn, unread_lister=unread_lister),
        _calendar_section(owner, today, tz, calendar_store),
        _hot_section(enabled_fn=research_enabled_fn, search_fn=research_search_fn),
        _todos_section(
            owner,
            today,
            moment,
            routine_store=routine_store,
            reminder_store=reminder_store,
        ),
    ]

    assembled = _judge("assemble", {"weekday": today.weekday()})
    by_key = {section.key: section for section in sections}
    sections = [by_key[key] for key in assembled["section_order"]]
    stamp = moment.strftime("%H:%M")
    lines = [
        f"晨间简报 · {today.month}月{today.day}日 "
        f"周{_WEEKDAYS[assembled['weekday']]}（{stamp} 生成）"
    ]
    for section in sections:
        lines.append("")
        lines.append(f"【{section.title} · {section.source} · {stamp}】")
        lines.extend(section.lines)
    lines.append("")
    lines.append("每节都标了来源与生成时间；读不到的源只写明读不到，不编内容。")
    return DailyBrief(
        date=today.isoformat(),
        generated_at=moment.isoformat(),
        text="\n".join(lines),
        sections=sections,
        elapsed_ms=int((time.monotonic() - started) * 1000),
    )


# ==================== 存档与运行记录 ====================


def default_archive_dir() -> Path:
    raw = (os.environ.get(ARCHIVE_DIR_ENV) or "").strip()
    if raw:
        return Path(raw).expanduser()
    return data_dir() / "morning_briefs"


class MorningBriefArchive(DatedArchive):
    """简报按日存档 + 运行记录：``YYYY-MM-DD.md`` 与 ``runs.jsonl``。"""

    def __init__(self, root: Optional[Path] = None) -> None:
        super().__init__(root, default_archive_dir)

    save_brief = DatedArchive.save
    load_brief = DatedArchive.load


# ==================== 生成 + 投递 + 留痕 ====================


def default_owner_account_id() -> str:
    """机主账号根（与 routines 默认聊天会话同一身份口径）；读不到返回空串。"""
    try:
        from src.kernels.identity import get_identity_manager

        node = get_identity_manager().account_root()
        return str(node.principal) if node is not None else ""
    except Exception:  # noqa: BLE001 - 身份未就绪时按无根处理，与既有口径一致
        return ""


def run_morning_brief(
    owner_account_id: str = "",
    *,
    now: Optional[datetime] = None,
    archive: Optional[MorningBriefArchive] = None,
    notify: Optional[Callable[[str], bool]] = None,
    **build_kwargs: Any,
) -> Dict[str, Any]:
    """跑一次完整链路：生成 → 存档 → 投递聊天 → 记运行记录。

    失败不静默：生成/存档抛错时记一条 failed 运行记录，并尽力往聊天
    留一句人话说明。返回运行记录 dict（同时已落 ``runs.jsonl``）。
    """
    archive = archive or MorningBriefArchive()
    if notify is None:
        from src.tasks.routines import notify_chat

        notify = notify_chat
    owner = str(owner_account_id or "")
    started_at = datetime.now(timezone.utc).isoformat()
    t0 = time.monotonic()
    record: Dict[str, Any] = {
        "date": None,
        "started_at": started_at,
        "owner_account_id": owner,
        "status": "failed",
        "delivered": False,
        "sources": {},
        "elapsed_ms": 0,
        "error": "",
        "archive_path": "",
    }
    try:
        brief = build_daily_brief(owner, now=now, **build_kwargs)
        path = archive.save_brief(brief.date, brief.text)
        record.update(
            {
                "date": brief.date,
                "status": "success",
                "sources": brief.sources_status(),
                "elapsed_ms": brief.elapsed_ms,
                "archive_path": str(path),
            }
        )
        record["delivered"] = bool(notify(brief.text))
        if not record["delivered"]:
            record["error"] = "chat_notify_failed"
    except Exception as exc:  # noqa: BLE001 - 失败要留痕 + 聊天人话说明
        record["error"] = f"{type(exc).__name__}: {exc}"
        record["elapsed_ms"] = int((time.monotonic() - t0) * 1000)
        logger.warning("morning brief run failed", exc_info=True)
        try:
            notify(
                "晨间简报今天没生成成，原因我记在简报的运行记录里了。"
                "你需要的话跟我说一声，我再试一次。"
            )
        except Exception:  # noqa: BLE001 - 通知本身失败也不能再抛
            logger.warning("morning brief failure notice failed", exc_info=True)
    try:
        archive.record_run(record)
    except Exception:  # noqa: BLE001 - 留痕失败只记日志，返回值仍如实带状态
        logger.warning("morning brief run record failed", exc_info=True)
    return record


# ==================== LocalScheduler 每日例程 ====================


def brief_hour() -> int:
    return env_hour(BRIEF_HOUR_ENV, DEFAULT_BRIEF_HOUR)


def next_morning_brief_run(now: Optional[datetime] = None) -> datetime:
    """下一个本地时间简报整点（aware datetime；入队时排程器自转 UTC 存库）。"""
    from src.tasks.reminder_time import next_local_hour_run

    return next_local_hour_run(brief_hour(), now)


def morning_brief_job_key(run_at: datetime) -> str:
    """按目标日期派生幂等键：同一天重复 seed 只留一条。"""
    return daily_job_key(MORNING_BRIEF_KEY_PREFIX, run_at)


def _next_chain(now):
    """next_run + job_key 两次判定批处理（同步，run_job_blocking 用）。"""
    run_at = next_morning_brief_run(now)
    return run_at, morning_brief_job_key(run_at)


async def execute_morning_brief(scheduler: Any, **payload: Any) -> Dict[str, Any]:
    """排程器处理器：跑一次简报链路，跑完按日自续排下一天。"""
    owner = str(payload.get("owner_account_id") or "") or default_owner_account_id()
    record = await run_job_blocking(run_morning_brief, owner)
    scheduler.audit_event(
        "local_scheduler.morning_brief",
        "success" if record.get("status") == "success" else "failure",
        {
            "date": record.get("date"),
            "delivered": bool(record.get("delivered")),
            "sources": {
                key: value.get("status")
                for key, value in (record.get("sources") or {}).items()
            },
            "scheduler_owner": scheduler.owner,
        },
    )
    next_run_at, job_key = await run_job_blocking(
        _next_chain, scheduler.now())
    # 自调度入队走工作线程（Wave 4 P1(a)），不用同步 enqueue 堵事件循环。
    await scheduler.enqueue_async(
        MORNING_BRIEF_JOB,
        run_at=next_run_at,
        job_key=job_key,
        payload={"owner_account_id": owner},
    )
    return {**record, "next_run_at": next_run_at.isoformat()}


def register_morning_brief_jobs(scheduler: Any) -> List[str]:
    """注册每日作业处理器（唯一判定 register_daily_job，backend-five23）；
    只读+按日存档覆盖、聊天投递不可重复，故不标 reentrant。"""
    return register_daily_job(scheduler, MORNING_BRIEF_JOB, execute_morning_brief)


def seed_morning_brief_jobs(
    scheduler: Any, *, now: Optional[datetime] = None
) -> int:
    """预约下一次每日作业（不是立刻跑）；同一天重复调用幂等。"""
    return seed_daily_job(scheduler, MORNING_BRIEF_JOB, next_morning_brief_run, morning_brief_job_key, now)
