"""S3-4 试点 Bot「内容巡检」契约：只读台账 → 进度对计划 → 异常判据
→ 人话报告 → 投递存档 → 每日作业。

全部假数据 + 假时钟演练：正常场景报平安不凑数；停摆 / 计数不符 /
逾期未动三类异常各有专测且证据数字原文并列；台账读不到如实报
读不到、绝不编数字；巡检全程不写台账文件（只读铁律专测）。
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from src.tasks import content_patrol
from src.tasks.content_patrol import (
    ANOMALY_COUNT_MISMATCH,
    ANOMALY_OVERDUE,
    ANOMALY_STALLED,
    CONTENT_PATROL_JOB,
    ContentPatrolArchive,
    DictLedgerSource,
    FileLedgerSource,
    LedgerLoadError,
    build_patrol_report,
    inspect_snapshot,
    next_content_patrol_run,
    register_content_patrol_jobs,
    run_content_patrol,
    seed_content_patrol_jobs,
    snapshot_from_rows,
)
from src.tasks.local_scheduler import PENDING, LocalScheduler

TZ = ZoneInfo("America/Tijuana")
# 2026-11-22 是周日；本地 09:00 作为"现在"。
NOW = datetime(2026, 11, 22, 9, 0, tzinfo=TZ)
TODAY = date(2026, 11, 22)


def _healthy_rows():
    return [
        {"item": "001", "group": "图片一线", "title": "面膜图组",
         "planned": 10, "done": 6, "status": "进行中",
         "last_activity": "2026-11-21", "due": "2026-11-30"},
        {"item": "002", "group": "图片一线", "title": "口红图组",
         "planned": 10, "done": 10, "status": "已完成",
         "last_activity": "2026-11-20", "due": "2026-11-21"},
        {"item": "003", "group": "视频一线", "title": "精华视频",
         "planned": 5, "done": 1, "status": "进行中",
         "last_activity": "2026-11-22", "due": "2026-11-29"},
    ]


def _stalled_rows():
    return [
        {"item": "010", "group": "视频二线", "title": "停摆的视频组",
         "planned": 8, "done": 2, "status": "进行中",
         "last_activity": "2026-11-10", "due": "2026-12-01"},
        {"item": "011", "group": "视频二线", "title": "今天刚动的组",
         "planned": 8, "done": 3, "status": "进行中",
         "last_activity": "2026-11-22", "due": "2026-12-01"},
    ]


def _report(rows, **kwargs):
    snapshot = snapshot_from_rows(rows, source="fixture")
    kwargs.setdefault("now", NOW)
    return build_patrol_report(snapshot, **kwargs)


# ---------- 正常场景：报平安，不凑数 ----------


def test_healthy_ledger_reports_all_clear():
    report = _report(_healthy_rows())
    assert report.anomalies == []
    assert report.total_planned == 25
    assert report.total_done == 17
    assert report.progress_pct == 68.0
    assert "已完成 17 / 计划 25（68.0%）" in report.text
    assert "无——进度在走" in report.text, "无异常必须如实报平安"
    assert "图片一线：6 / 10" not in report.text  # 分组是 done/planned 合计口径
    assert "图片一线：16 / 20（2 条）" in report.text


def test_completed_entry_with_old_activity_is_not_stalled():
    rows = [
        {"item": "020", "group": "图片线", "title": "早已完成",
         "planned": 4, "done": 4, "status": "已完成",
         "last_activity": "2026-10-01", "due": "2026-10-02"},
    ]
    report = _report(rows)
    assert report.anomalies == [], "已完成的条目再久没动也不算停摆/逾期"


# ---------- 停摆判据 ----------


def test_stalled_entry_flagged_with_evidence():
    snapshot = snapshot_from_rows(_stalled_rows(), source="fixture")
    anomalies = inspect_snapshot(snapshot, today=TODAY, stall_threshold_days=2)
    stalled = [a for a in anomalies if a.kind == ANOMALY_STALLED]
    assert len(stalled) == 1
    assert stalled[0].evidence["last_activity"] == "2026-11-10"
    assert stalled[0].evidence["idle_days"] == 12
    assert stalled[0].evidence["done"] == 2 and stalled[0].evidence["planned"] == 8
    assert "已经 12 天没动" in stalled[0].message


def test_entry_without_activity_date_is_not_judged_stalled():
    rows = [
        {"item": "030", "group": "图片线", "title": "没日期的条目",
         "planned": 3, "done": 0, "status": "进行中"},
    ]
    snapshot = snapshot_from_rows(rows, source="fixture")
    anomalies = inspect_snapshot(snapshot, today=TODAY, stall_threshold_days=2)
    assert [a for a in anomalies if a.kind == ANOMALY_STALLED] == [], "无证据不判"


# ---------- 计数不符判据 ----------


def test_count_mismatch_declared_vs_summed():
    snapshot = snapshot_from_rows(
        _healthy_rows(), source="fixture", declared_done=99, declared_planned=25
    )
    anomalies = inspect_snapshot(snapshot, today=TODAY, stall_threshold_days=2)
    mismatch = [a for a in anomalies if a.kind == ANOMALY_COUNT_MISMATCH]
    assert len(mismatch) == 1
    assert mismatch[0].evidence == {"declared_done": 99, "summed_done": 17}
    assert "自报完成总数 99" in mismatch[0].message
    assert "逐行加总是 17" in mismatch[0].message


def test_count_mismatch_done_exceeds_planned_and_duplicate_ids():
    rows = [
        {"item": "040", "group": "图片线", "title": "超额条目",
         "planned": 5, "done": 7, "status": "进行中",
         "last_activity": "2026-11-22"},
        {"item": "040", "group": "图片线", "title": "重复编号",
         "planned": 5, "done": 1, "status": "进行中",
         "last_activity": "2026-11-22"},
    ]
    snapshot = snapshot_from_rows(rows, source="fixture")
    anomalies = inspect_snapshot(snapshot, today=TODAY, stall_threshold_days=2)
    kinds = [a.kind for a in anomalies]
    assert kinds.count(ANOMALY_COUNT_MISMATCH) == 2
    dup = [a for a in anomalies if a.evidence.get("occurrences") == 2]
    over = [a for a in anomalies if a.evidence.get("done") == 7]
    assert dup and over


# ---------- 逾期判据 ----------


def test_overdue_entry_flagged_with_evidence():
    rows = [
        {"item": "050", "group": "视频线", "title": "逾期的组",
         "planned": 6, "done": 2, "status": "进行中",
         "last_activity": "2026-11-22", "due": "2026-11-15"},
    ]
    snapshot = snapshot_from_rows(rows, source="fixture")
    anomalies = inspect_snapshot(snapshot, today=TODAY, stall_threshold_days=2)
    overdue = [a for a in anomalies if a.kind == ANOMALY_OVERDUE]
    assert len(overdue) == 1
    assert overdue[0].evidence["due"] == "2026-11-15"
    assert overdue[0].evidence["overdue_days"] == 7
    assert "已过 7 天" in overdue[0].message


# ---------- 台账读不到：如实报，不编数字 ----------


def test_missing_ledger_file_raises_load_error(tmp_path):
    source = FileLedgerSource(tmp_path / "nope.xlsx")
    try:
        source.load()
    except LedgerLoadError as exc:
        assert "不存在" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("缺文件必须抛 LedgerLoadError")


def test_run_with_missing_ledger_reports_unreadable(tmp_path):
    sent = []
    archive = ContentPatrolArchive(root=tmp_path / "patrols")
    record = run_content_patrol(
        FileLedgerSource(tmp_path / "nope.json"),
        now=NOW,
        archive=archive,
        notify=lambda text: sent.append(text) or True,
    )
    assert record["status"] == "success"
    assert record["sources"]["ledger"]["status"] == "error"
    assert sent and "台账读不到" in sent[0]
    assert "没有编任何数字" in sent[0]
    assert archive.load_report("2026-11-22") is not None
    runs = archive.list_runs()
    assert len(runs) == 1 and runs[0]["anomalies"] == 0


def test_run_without_configured_ledger_reports_unconfigured(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_CONTENT_PATROL_LEDGER", raising=False)
    sent = []
    record = run_content_patrol(
        None,
        now=NOW,
        archive=ContentPatrolArchive(root=tmp_path / "patrols"),
        notify=lambda text: sent.append(text) or True,
    )
    assert record["sources"]["ledger"]["status"] == "error"
    assert sent and "还没设置内容巡检台账的位置" in sent[0]


# ---------- 文件适配器（json / csv / xlsx）与只读铁律 ----------


def test_json_and_csv_adapters(tmp_path):
    json_path = tmp_path / "ledger.json"
    json_path.write_text(
        json.dumps({"declared_done": 17, "entries": _healthy_rows()}),
        encoding="utf-8",
    )
    snapshot = FileLedgerSource(json_path).load()
    assert len(snapshot.entries) == 3 and snapshot.declared_done == 17

    csv_path = tmp_path / "ledger.csv"
    csv_path.write_text(
        "编号,组,标题,计划,完成,状态,最后活动,截止\n"
        "001,图片一线,面膜图组,10,6,进行中,2026-11-21,2026-11-30\n",
        encoding="utf-8",
    )
    snapshot = FileLedgerSource(csv_path).load()
    assert len(snapshot.entries) == 1
    entry = snapshot.entries[0]
    assert entry.item == "001" and entry.planned == 10 and entry.done == 6
    assert entry.last_activity.isoformat() == "2026-11-21"


def _write_fixture_xlsx(path: Path) -> None:
    """最小 .xlsx 夹具：标题行在前、中文表头、共享字符串 + 数字格。"""
    shared = [
        "内容生产台账（夹具）", "编号", "组", "标题", "计划", "完成",
        "状态", "最后活动", "截止日期",
        "001", "图片一线", "面膜图组", "进行中", "2026-11-21", "2026-11-30",
        "002", "视频一线", "停摆视频组", "2026-11-01", "2026-12-05",
    ]
    si = "".join(f"<si><t>{text}</t></si>" for text in shared)
    shared_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        f'count="{len(shared)}" uniqueCount="{len(shared)}">{si}</sst>'
    )

    def s(idx):
        return f'<c t="s"><v>{idx}</v></c>'

    def n(val):
        return f"<c><v>{val}</v></c>"

    rows = [
        f"<row>{s(0)}</row>",
        f"<row>{s(1)}{s(2)}{s(3)}{s(4)}{s(5)}{s(6)}{s(7)}{s(8)}</row>",
        f"<row>{s(9)}{s(10)}{s(11)}{n(10)}{n(6)}{s(12)}{s(13)}{s(14)}</row>",
        f"<row>{s(15)}{s(16)}{s(17)}{n(8)}{n(2)}{s(12)}{s(18)}{s(19)}</row>",
    ]
    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{''.join(rows)}</sheetData></worksheet>"
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("xl/sharedStrings.xml", shared_xml)
        archive.writestr("xl/worksheets/sheet1.xml", sheet_xml)


def test_xlsx_adapter_maps_headers_after_title_row(tmp_path):
    path = tmp_path / "ledger.xlsx"
    _write_fixture_xlsx(path)
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    snapshot = FileLedgerSource(path).load()
    assert len(snapshot.entries) == 2
    first, second = snapshot.entries
    assert first.item == "001" and first.group == "图片一线"
    assert first.planned == 10 and first.done == 6
    assert first.last_activity.isoformat() == "2026-11-21"
    assert second.title == "停摆视频组"
    # 只读铁律：巡检加载后文件逐字节不变
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before


def test_xlsx_stalled_scenario_end_to_end(tmp_path):
    path = tmp_path / "ledger.xlsx"
    _write_fixture_xlsx(path)
    report = build_patrol_report(FileLedgerSource(path).load(), now=NOW)
    stalled = [a for a in report.anomalies if a.kind == ANOMALY_STALLED]
    assert len(stalled) == 1
    assert stalled[0].evidence["idle_days"] == 21
    assert "[停摆]" in report.text


def test_xlsx_without_mappable_header_is_honest_error(tmp_path):
    path = tmp_path / "alien.xlsx"
    shared_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        "<si><t>随便写点什么</t></si></sst>"
    )
    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetData><row><c t="s"><v>0</v></c></row></sheetData></worksheet>'
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("xl/sharedStrings.xml", shared_xml)
        archive.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    try:
        FileLedgerSource(path).load()
    except LedgerLoadError as exc:
        assert "版式" in str(exc) or "映射" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("版式对不上必须如实抛 LedgerLoadError，不许猜数字")


# ---------- 投递 + 存档 + runs 记账 ----------


def test_run_delivers_archives_and_records(tmp_path):
    sent = []
    archive = ContentPatrolArchive(root=tmp_path / "patrols")
    record = run_content_patrol(
        DictLedgerSource(_stalled_rows()),
        now=NOW,
        archive=archive,
        notify=lambda text: sent.append(text) or True,
    )
    assert record["status"] == "success"
    assert record["delivered"] is True
    assert record["date"] == "2026-11-22"
    assert record["anomalies"] == 1
    assert record["progress"] == {"planned": 16, "done": 5, "pct": 31.2}
    assert sent and "内容巡检" in sent[0] and "停摆" in sent[0]
    assert archive.load_report("2026-11-22") is not None
    runs = archive.list_runs()
    assert len(runs) == 1 and runs[0]["sources"]["ledger"]["status"] == "ok"


def test_run_failure_records_and_notifies_in_plain_words(tmp_path):
    blocker = tmp_path / "not-a-dir"
    blocker.write_text("x", encoding="utf-8")
    archive = ContentPatrolArchive(root=blocker)  # 存档根是文件：保存必失败
    sent = []
    record = run_content_patrol(
        DictLedgerSource(_healthy_rows()),
        now=NOW,
        archive=archive,
        notify=lambda text: sent.append(text) or True,
    )
    assert record["status"] == "failed"
    assert record["error"], "失败记录必须带原因"
    assert sent and "没跑成" in sent[0], "失败要在聊天留一句人话说明"


def test_archive_roundtrip(tmp_path):
    archive = ContentPatrolArchive(root=tmp_path / "patrols")
    path = archive.save_report("2026-11-22", "巡检正文")
    assert path.exists()
    assert archive.load_report("2026-11-22") == "巡检正文"
    assert archive.load_report("2026-11-23") is None
    assert archive.list_dates() == ["2026-11-22"]
    archive.record_run({"date": "2026-11-22", "status": "success"})
    archive.record_run({"date": "2026-11-22", "status": "failed"})
    assert [r["status"] for r in archive.list_runs()] == ["success", "failed"]


# ---------- LocalScheduler 每日作业 ----------


def _scheduler(tmp_path: Path) -> LocalScheduler:
    return LocalScheduler(
        str(tmp_path / "sched.db"),
        tick_seconds=0.05,
        audit_sink=lambda action, outcome, details: None,
    )


def _patrol_pending(scheduler: LocalScheduler) -> list:
    return [
        job for job in scheduler.list_jobs(PENDING, 50)
        if job["job_name"] == CONTENT_PATROL_JOB
    ]


def test_next_run_is_next_patrol_hour():
    monday_7am = datetime(2026, 11, 16, 7, 0, tzinfo=timezone.utc)
    target = next_content_patrol_run(monday_7am)
    assert target > monday_7am
    assert target.minute == 0 and target.second == 0
    assert target.hour == content_patrol.patrol_hour()


def test_seed_is_idempotent_per_day(tmp_path):
    scheduler = _scheduler(tmp_path)
    register_content_patrol_jobs(scheduler)
    first = seed_content_patrol_jobs(scheduler)
    second = seed_content_patrol_jobs(scheduler)
    assert first == second
    assert len(_patrol_pending(scheduler)) == 1
    scheduler.close()


def test_execute_runs_chain_and_reschedules_next_day(tmp_path, monkeypatch):
    scheduler = _scheduler(tmp_path)
    register_content_patrol_jobs(scheduler)
    monkeypatch.setattr(
        content_patrol,
        "run_content_patrol",
        lambda: {
            "status": "success", "date": "2026-11-22",
            "delivered": True, "anomalies": 1,
            "sources": {"ledger": {"status": "ok"}},
        },
    )
    result = asyncio.run(content_patrol.execute_content_patrol(scheduler))
    assert result["status"] == "success"
    assert result["next_run_at"]
    assert len(_patrol_pending(scheduler)) == 1, "跑完必须自续排下一天且只一条"
    scheduler.close()


def test_register_local_jobs_includes_content_patrol(tmp_path):
    # local_handlers 的导入链需要 cryptography（仓库正典测试解释器
    # venv-v6 具备；缺该包的环境里此集成例无法收集，单测内延迟导入
    # 使其余用例不受牵连——与晨间简报线在 venv-v6 跑全量的口径一致）。
    from src.tasks.local_handlers import register_local_jobs

    scheduler = _scheduler(tmp_path)
    registered = register_local_jobs(scheduler)
    assert CONTENT_PATROL_JOB in registered
    assert len(_patrol_pending(scheduler)) == 1
    scheduler.close()
