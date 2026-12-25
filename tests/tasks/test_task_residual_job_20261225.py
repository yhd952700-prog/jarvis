"""residual_report 生产定时产出（观察窗证据落盘）。

口径：走 LocalScheduler 每日作业（唯一周期调度权威，不造第二套）；
证据落数据目录、轮转有界；损坏 fail-closed（报告标错不假绿、
不崩）；observation_db 缺失如实标无证据，绝不伪造零调用。
"""
from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime

import pytest

from src.tasks.task_residual_job import (
    TASK_RESIDUAL_JOB,
    produce_residual_evidence,
)

NOW = datetime(2026, 12, 25, 4, 0, tzinfo=UTC)


def _ledger(tmp_path):
    path = tmp_path / "ledger.db"
    conn = sqlite3.connect(str(path))
    conn.execute(
        "CREATE TABLE tasks(task_id TEXT, title TEXT, status TEXT,"
        " source TEXT, space_id TEXT, human_hold INTEGER)")
    conn.commit()
    conn.close()
    return str(path)


def _sources(tmp_path, **over):
    sources = {
        "ledger_db": _ledger(tmp_path),
        "company_space_db": str(tmp_path / "missing-company.db"),
        "goals_json": str(tmp_path / "missing-goals.json"),
        "legacy_spaces_db": str(tmp_path / "missing-legacy.db"),
        "drafts_db": str(tmp_path / "missing-drafts.db"),
        "scheduler_db": str(tmp_path / "missing-sched.db"),
        "routines_db": str(tmp_path / "missing-routines.db"),
        "observation_db": str(tmp_path / "missing-observation.db"),
    }
    sources.update(over)
    return sources


def test_produce_writes_dated_and_latest_without_fake_zero(tmp_path):
    out = tmp_path / "reports"
    summary = produce_residual_evidence(
        report_dir=out, sources=_sources(tmp_path), now=NOW)
    dated = out / "residual-20261225-040000.json"
    latest = out / "latest.json"
    assert dated.is_file()
    assert latest.is_file()
    envelope = json.loads(dated.read_text(encoding="utf-8"))
    assert envelope == json.loads(latest.read_text(encoding="utf-8"))
    assert envelope["status"] == "ok"
    assert envelope["job"] == TASK_RESIDUAL_JOB
    report = envelope["report"]
    # observation_db 缺失：无证据，total 绝不伪造为 0，consistent 不假绿。
    obs = report["legacy_space_tasks"]["read_observation"]
    assert obs["present"] is False
    assert obs["total"] is None
    assert report["consistent"] is False
    assert summary["consistent"] is False
    assert summary["observation_present"] is False
    window = envelope["observation_window"]
    assert window["present"] is False
    assert window["started_at"] is None
    assert window["total"] is None
    assert window["zero_call_evidence"] is False
    # 缺失源不被报告函数建库。
    assert not (tmp_path / "missing-observation.db").exists()


def test_produce_rotation_bounded_and_keeps_unrelated(tmp_path):
    out = tmp_path / "reports"
    out.mkdir()
    for day in range(1, 36):
        (out / f"residual-202611{day:02d}-000000.json").write_text("{}")
    (out / "keep-me.txt").write_text("x")
    produce_residual_evidence(
        report_dir=out, sources=_sources(tmp_path), now=NOW, keep=30)
    dated = sorted(p.name for p in out.glob("residual-*.json"))
    assert len(dated) == 30
    assert dated[-1] == "residual-20261225-040000.json"
    assert (out / "keep-me.txt").is_file()


def test_corrupt_ledger_marks_error_not_green(tmp_path):
    sources = _sources(tmp_path)
    bad = tmp_path / "ledger.db"
    bad.write_bytes(b"not a database at all")
    sources["ledger_db"] = str(bad)
    out = tmp_path / "reports"
    summary = produce_residual_evidence(
        report_dir=out, sources=sources, now=NOW)
    envelope = json.loads(
        (out / "latest.json").read_text(encoding="utf-8"))
    assert envelope["report"]["ledger_unreadable"] is True
    assert envelope["report"]["consistent"] is False
    assert summary["consistent"] is False


def test_report_failure_writes_error_evidence_and_raises(
        tmp_path, monkeypatch):
    import src.gateway.task_unify_residual as residual

    def _boom(**_kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(residual, "residual_report", _boom)
    out = tmp_path / "reports"
    with pytest.raises(RuntimeError, match="boom"):
        produce_residual_evidence(
            report_dir=out, sources=_sources(tmp_path), now=NOW)
    envelope = json.loads(
        (out / "latest.json").read_text(encoding="utf-8"))
    assert envelope["status"] == "error"
    assert envelope["consistent"] is False
    assert "boom" in envelope["error"]


def test_manifest_registers_daily_job_once():
    from src.tasks import local_handlers

    specs = [s for s in local_handlers.local_job_manifest()
             if s.name == TASK_RESIDUAL_JOB]
    assert len(specs) == 1
    spec = specs[0]
    assert spec.reentrant is True
    assert spec.seed
    assert spec.seed_order == 10
    orders = [s.seed_order for s in local_handlers.local_job_manifest()
              if s.seed]
    assert len(orders) == len(set(orders))
    assert callable(getattr(local_handlers, spec.handler_factory))
    assert callable(getattr(local_handlers, spec.seed))


@pytest.mark.asyncio
async def test_interval_handler_enqueues_next_and_writes_evidence(
        tmp_path, monkeypatch):
    from src.tasks import local_handlers
    from src.tasks.local_scheduler import LocalScheduler

    monkeypatch.setenv(
        "JARVIS_TASK_RESIDUAL_REPORT_DIR", str(tmp_path / "reports"))
    scheduler = LocalScheduler(str(tmp_path / "sched.db"))
    local_handlers.register_local_jobs(scheduler)
    assert TASK_RESIDUAL_JOB in scheduler.registered_jobs()
    result = await local_handlers.task_residual_poll(scheduler, interval_seconds=3600)
    assert result["status"] == "ok"
    assert (tmp_path / "reports" / "latest.json").is_file()
    # 下一日链已入队（先排下一日，失败也不断链）。
    conn = sqlite3.connect(str(tmp_path / "sched.db"))
    rows = conn.execute(
        "SELECT job_key, status FROM local_jobs WHERE job_name=?",
        (TASK_RESIDUAL_JOB,)).fetchall()
    conn.close()
    assert len(rows) == 1
    assert rows[0][1] == "pending"


def test_started_at_missing_total_zero_is_not_zero_call_evidence(tmp_path):
    obs = tmp_path / "observation.db"
    conn = sqlite3.connect(str(obs))
    conn.execute(
        "CREATE TABLE legacy_space_read_counts(kind TEXT, count INTEGER,"
        " first_seen REAL, last_seen REAL)")
    conn.commit()
    conn.close()
    out = tmp_path / "reports"
    summary = produce_residual_evidence(
        report_dir=out,
        sources=_sources(tmp_path, observation_db=str(obs)), now=NOW)
    window = json.loads(
        (out / "latest.json").read_text(encoding="utf-8")
    )["observation_window"]
    assert window["present"] is True
    assert window["started_at"] is None
    assert window["total"] == 0
    # 观察窗起点未知：total=0 不得读成零调用证据。
    assert window["zero_call_evidence"] is False
    assert summary["zero_call_evidence"] is False
