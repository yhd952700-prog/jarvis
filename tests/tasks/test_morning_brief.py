"""S3-2 试点 Bot「晨间简报」契约：四源聚合 + 逐源降级 + 存档留痕 + 每日例程。

全部假数据 + 假时钟演练：四源齐全时简报完整；邮箱未接通走降级节且
绝不拉邮件；日历空如实；热点关时标注；单源抛错只坏一节；生成失败
记运行记录并在聊天留人话说明。
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from src.ai.web_research import ResearchReport, SourceItem
from src.tasks import morning_brief
from src.tasks.local_handlers import register_local_jobs
from src.tasks.local_scheduler import PENDING, LocalScheduler
from src.tasks.morning_brief import (
    MORNING_BRIEF_JOB,
    MorningBriefArchive,
    build_daily_brief,
    next_morning_brief_run,
    register_morning_brief_jobs,
    run_morning_brief,
    seed_morning_brief_jobs,
)

TZ = ZoneInfo("America/Tijuana")
# 2026-11-18 是周三；本地 08:00 作为"现在"。
NOW = datetime(2026, 11, 18, 8, 0, tzinfo=TZ)


class _Event:
    def __init__(self, title, start):
        self.title = title
        self.start = start


class _FakeCalendarStore:
    def __init__(self, events=None, raises=False):
        self._events = events or []
        self._raises = raises

    def list(self, start=None, end=None, account_ids=None):
        assert account_ids == ["alice"], "简报只能看本人日程"
        if self._raises:
            raise RuntimeError("calendar db locked")
        return list(self._events)


class _FakeRoutineStore:
    """daily_digest 现算口径需要的最小例程库：一条今天到点的例程。"""

    def list_routines(self, owners=None, limit=100):
        # digest cuts the day in America/Tijuana; a UTC "today 09:00"
        # is tomorrow there in the evening and the routine vanished.
        due = datetime.now(TZ).replace(hour=9, minute=0, second=0,
                                       microsecond=0)
        return [{
            "routine_id": "r-daily",
            "name": "每日汇总",
            "enabled": 1,
            "action_kind": "chat_message",
            "next_run_at": due.timestamp(),
        }]

    def list_runs(self, routine_id, limit=5):
        return []


class _FakeReminderStore:
    def list(self, user_id, status=None, limit=100):
        return [{
            "title": "吃药", "repeat_kind": "daily",
            "hour": 9, "minute": 0, "weekday": None, "run_at": "",
        }]


def _connected_status():
    return {"connected": True, "provider": "gmail", "config_entry": "设置 → 连接"}


def _unread(max_results):
    return [
        {"from": "客户 A", "subject": "报价单确认", "snippet": "请确认附件报价"},
        {"from": "物流 B", "subject": "航班延误", "snippet": "延误两小时"},
    ]


def _hot_report():
    return ResearchReport(
        query="今日热点新闻",
        search_phrase="今日热点新闻",
        fetched_at="2026-11-18T16:00:00Z",
        sources=[SourceItem(title="某地发布新政策", url="https://example.com/1", site="example.com")],
        providers=["fake"],
        ok=True,
    )


def _full_kwargs(**overrides):
    kwargs = dict(
        now=NOW,
        mailbox_status_fn=_connected_status,
        unread_lister=_unread,
        calendar_store=_FakeCalendarStore(
            [_Event("客户会议", datetime(2026, 11, 18, 14, 0, tzinfo=TZ))]
        ),
        research_enabled_fn=lambda: True,
        research_search_fn=lambda query, limit=5: _hot_report(),
        routine_store=_FakeRoutineStore(),
        reminder_store=_FakeReminderStore(),
    )
    kwargs.update(overrides)
    return kwargs


def test_full_brief_has_all_four_sections():
    brief = build_daily_brief("alice", **_full_kwargs())
    text = brief.text
    assert "晨间简报" in text
    # 邮箱节：真实未读内容
    assert "【邮箱 · Gmail" in text
    assert "未读邮件 2 封" in text
    assert "报价单确认" in text
    # 日历节
    assert "【日历 · 日历台账" in text
    assert "14:00 客户会议" in text
    # 热点节
    assert "【热点 · 联网只读检索" in text
    assert "某地发布新政策" in text
    # 待办节：daily_digest 现算 + 提醒
    assert "【今日待办" in text
    assert "每日汇总" in text
    assert "09:00 吃药" in text
    # 四源状态全 ok
    statuses = {k: v["status"] for k, v in brief.sources_status().items()}
    assert statuses == {
        "email": "ok", "calendar": "ok", "hot": "ok", "todos": "ok",
    }


def test_email_not_connected_degrades_and_never_fetches():
    called = {"lister": False}

    def lister(max_results):
        called["lister"] = True
        return _unread(max_results)

    brief = build_daily_brief(
        "alice",
        **_full_kwargs(
            mailbox_status_fn=lambda: {
                "connected": False,
                "provider": None,
                "config_entry": "设置 → 邮件接入（还没接好邮箱）",
            },
            unread_lister=lister,
        ),
    )
    assert "邮箱未接通" in brief.text
    assert "报价单确认" not in brief.text, "未接通时绝不许编邮件内容"
    assert called["lister"] is False, "未接通路径绝不拉邮件"
    assert brief.sources_status()["email"]["status"] == "degraded"
    assert brief.sources_status()["email"]["detail"] == "mailbox_not_connected"
    # 其余三节不受影响
    assert "14:00 客户会议" in brief.text
    assert "某地发布新政策" in brief.text


def test_calendar_empty_says_so():
    brief = build_daily_brief(
        "alice", **_full_kwargs(calendar_store=_FakeCalendarStore([]))
    )
    assert "今天没有日程。" in brief.text
    assert brief.sources_status()["calendar"]["status"] == "ok"


def test_hot_disabled_is_labelled_and_search_not_called():
    called = {"search": False}

    def search(query, limit=5):
        called["search"] = True
        return _hot_report()

    brief = build_daily_brief(
        "alice",
        **_full_kwargs(
            research_enabled_fn=lambda: False,
            research_search_fn=search,
        ),
    )
    assert "热点检索没开" in brief.text
    assert called["search"] is False, "开关没开时绝不许真检索"
    assert brief.sources_status()["hot"]["status"] == "degraded"


def test_hot_search_without_sources_is_honest():
    empty = ResearchReport(
        query="今日热点新闻", search_phrase="今日热点新闻",
        fetched_at="2026-11-18T16:00:00Z", sources=[], providers=["fake"],
        ok=False, error="hackernews: timeout",
    )
    brief = build_daily_brief(
        "alice",
        **_full_kwargs(research_search_fn=lambda query, limit=5: empty),
    )
    assert "没有拿到可用来源" in brief.text
    assert "hackernews: timeout" in brief.text
    assert brief.sources_status()["hot"]["status"] == "degraded"


def test_one_source_failure_only_breaks_its_section():
    brief = build_daily_brief(
        "alice",
        **_full_kwargs(calendar_store=_FakeCalendarStore(raises=True)),
    )
    assert "日程：暂时读不到" in brief.text
    assert brief.sources_status()["calendar"]["status"] == "error"
    # 其余节照常
    assert "报价单确认" in brief.text
    assert "某地发布新政策" in brief.text
    assert "09:00 吃药" in brief.text


def test_archive_roundtrip_and_run_records(tmp_path):
    archive = MorningBriefArchive(root=tmp_path / "briefs")
    path = archive.save_brief("2026-11-18", "简报正文")
    assert path.exists()
    assert archive.load_brief("2026-11-18") == "简报正文"
    assert archive.load_brief("2026-11-19") is None
    assert archive.list_dates() == ["2026-11-18"]
    archive.record_run({"date": "2026-11-18", "status": "success"})
    archive.record_run({"date": "2026-11-18", "status": "failed"})
    runs = archive.list_runs()
    assert [r["status"] for r in runs] == ["success", "failed"]


def test_run_morning_brief_delivers_archives_and_records(tmp_path):
    sent = []
    archive = MorningBriefArchive(root=tmp_path / "briefs")
    record = run_morning_brief(
        "alice",
        archive=archive,
        notify=lambda text: sent.append(text) or True,
        **_full_kwargs(),
    )
    assert record["status"] == "success"
    assert record["delivered"] is True
    assert record["date"] == "2026-11-18"
    assert sent and "晨间简报" in sent[0]
    assert archive.load_brief("2026-11-18") is not None
    runs = archive.list_runs()
    assert len(runs) == 1 and runs[0]["status"] == "success"
    assert runs[0]["sources"]["email"]["status"] == "ok"


def test_run_failure_records_and_notifies_in_plain_words(tmp_path):
    blocker = tmp_path / "not-a-dir"
    blocker.write_text("x", encoding="utf-8")
    archive = MorningBriefArchive(root=blocker)  # 存档根是文件：保存必失败
    sent = []
    record = run_morning_brief(
        "alice",
        archive=archive,
        notify=lambda text: sent.append(text) or True,
        **_full_kwargs(),
    )
    assert record["status"] == "failed"
    assert record["error"], "失败记录必须带原因"
    assert sent and "没生成成" in sent[0], "失败要在聊天留一句人话说明"


def _scheduler(tmp_path: Path) -> LocalScheduler:
    return LocalScheduler(
        str(tmp_path / "sched.db"),
        tick_seconds=0.05,
        audit_sink=lambda action, outcome, details: None,
    )


def _brief_pending(scheduler: LocalScheduler) -> list:
    return [
        job for job in scheduler.list_jobs(PENDING, 50)
        if job["job_name"] == MORNING_BRIEF_JOB
    ]


def test_next_run_is_next_brief_hour():
    monday_7am = datetime(2026, 11, 16, 7, 0, tzinfo=timezone.utc)
    target = next_morning_brief_run(monday_7am)
    assert target > monday_7am
    assert target.minute == 0 and target.second == 0
    assert target.hour == morning_brief.brief_hour()


def test_seed_is_idempotent_per_day(tmp_path):
    scheduler = _scheduler(tmp_path)
    register_morning_brief_jobs(scheduler)
    first = seed_morning_brief_jobs(scheduler)
    second = seed_morning_brief_jobs(scheduler)
    assert first == second
    assert len(_brief_pending(scheduler)) == 1
    scheduler.close()


def test_execute_runs_chain_and_reschedules_next_day(tmp_path, monkeypatch):
    scheduler = _scheduler(tmp_path)
    register_morning_brief_jobs(scheduler)
    monkeypatch.setattr(
        morning_brief,
        "run_morning_brief",
        lambda owner: {
            "status": "success", "date": "2026-11-18",
            "delivered": True, "sources": {"email": {"status": "degraded"}},
        },
    )
    result = asyncio.run(
        morning_brief.execute_morning_brief(
            scheduler, owner_account_id="alice"
        )
    )
    assert result["status"] == "success"
    assert result["next_run_at"]
    assert len(_brief_pending(scheduler)) == 1, "跑完必须自续排下一天且只一条"
    scheduler.close()


def test_register_local_jobs_includes_morning_brief(tmp_path):
    scheduler = _scheduler(tmp_path)
    registered = register_local_jobs(scheduler)
    assert MORNING_BRIEF_JOB in registered
    assert len(_brief_pending(scheduler)) == 1
    scheduler.close()
