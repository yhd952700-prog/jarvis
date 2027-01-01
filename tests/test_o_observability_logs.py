"""o-observ：回填/sweeper/保留清理成功路径 INFO 可观测锁定。

口径：有实际回收/清理/回填才打一行 INFO（计数/耗时/类别），
绝不带内容/凭据/条目 id/员工隐私/文件全路径；零动作一轮不打
（sweeper 默认 30s 周期，零轮打行纯刷屏）；audit_over_cap 只
在数值变化时打一行。默认值（审计180天/备份90天5份/claim30天
10000）未与 Hughes 确认，本文件不锁定其数值、只锁定日志形态。
"""
from __future__ import annotations

import logging
import time

import pytest

from src.gateway import skill_draft_auto
from src.gateway.skill_draft_auto import backfill_evidence_shingles, evidence_fingerprints
from src.permission_center.claim_sweeper import ClaimSweeper
from src.workbench.identity_startup import run_backfill_backup_retention

SENTINEL = "sentinel-secret-must-not-leak-9f3a"


def _info_lines(caplog, needle):
    return [r.getMessage() for r in caplog.records
            if r.levelno == logging.INFO and needle in r.getMessage()]


def _assert_no_leak_in_info(caplog, *needles):
    """counts-only 口径只管成功路径 INFO（本文件头）：断言哨兵/路径
    不出现在任何 logger 的 INFO 记录里。

    不查 caplog.text 全级别：CI shard8 实测前置用例泄漏的后台线程
    在本用例窗口内构造 identity manager，其 WARNING 带注册表全
    路径（运维诊断，落盘/控制台经 RedactingFormatter 脱敏为
    ``<本地路径>/human_identities.json``），与被测 INFO 无关，
    全级别断言会被这类串入记录误伤成 flake。INFO 仍全 logger 查，
    被测功能若把哨兵/路径打进 INFO 照样红。
    """
    for record in caplog.records:
        if record.levelno != logging.INFO:
            continue
        message = record.getMessage()
        for needle in needles:
            assert needle not in message, (
                f"{needle!r} leaked into INFO log "
                f"{record.name}: {message}")


class _FakeSweeperService:
    """sweeper 汇总行单测替身：行内带敏感 id，日志绝不可带出。"""

    def __init__(self):
        self.released_rows = []
        self.purged_rows = []
        self.audit_outcome = {"purged": [], "over_cap": 0}
        self.store = type("S", (), {
            "count_expired_finalized": staticmethod(lambda: 0)})()

    def reconcile_expired_claims(self, limit=None):
        rows, self.released_rows = self.released_rows, []
        return rows

    def purge_terminal_claims(self, retention_days=None,
                              max_rows=None, limit=None):
        rows, self.purged_rows = self.purged_rows, []
        return rows

    def purge_audit_events(self, retention_days=None,
                           max_rows=None, limit=None):
        return self.audit_outcome


def test_sweeper_action_info_counts_only(caplog):
    svc = _FakeSweeperService()
    svc.released_rows = [{"claim_id": SENTINEL}]
    svc.purged_rows = [{"claim_id": SENTINEL, "state": "completed"}]
    svc.audit_outcome = {"purged": [{"audit_event_id": SENTINEL}],
                         "over_cap": 2}
    with caplog.at_level(logging.INFO):
        result = ClaimSweeper(svc).sweep_once()
    assert result["released"] == result["purged"] == 1
    lines = _info_lines(caplog, "approval claim sweep released=")
    assert len(lines) == 1
    assert "released=1 purged=1 audit_purged=1 audit_over_cap=2" in lines[0]
    assert "duration_ms=" in lines[0]
    _assert_no_leak_in_info(caplog, SENTINEL)


def test_sweeper_zero_round_silent_and_over_cap_change_only(caplog):
    svc = _FakeSweeperService()
    sweeper = ClaimSweeper(svc)
    with caplog.at_level(logging.INFO):
        sweeper.sweep_once()
        sweeper.sweep_once()
    assert _info_lines(caplog, "approval claim sweep") == []
    svc.audit_outcome = {"purged": [], "over_cap": 3}
    with caplog.at_level(logging.INFO):
        sweeper.sweep_once()
        sweeper.sweep_once()  # 同值不重打
    lines = _info_lines(caplog, "audit_over_cap=3")
    assert len(lines) == 1
    svc.audit_outcome = {"purged": [], "over_cap": 0}
    with caplog.at_level(logging.INFO):
        sweeper.sweep_once()
    assert len(_info_lines(caplog, "audit_over_cap=0")) == 1


def test_sweeper_start_info(caplog):
    sweeper = ClaimSweeper(_FakeSweeperService(), interval_seconds=3600)
    try:
        with caplog.at_level(logging.INFO):
            assert sweeper.start() is True
    finally:
        sweeper.stop()
    assert _info_lines(caplog, "approval claim sweeper started")


def test_backup_retention_info_counts_only(tmp_path, caplog, monkeypatch):
    for env in ("JARVIS_BACKFILL_BACKUP_RETENTION",
                "JARVIS_BACKFILL_BACKUP_RETENTION_DAYS",
                "JARVIS_BACKFILL_BACKUP_RETENTION_MAX_COUNT"):
        monkeypatch.delenv(env, raising=False)
    source = tmp_path / f"{SENTINEL}.json"
    source.write_text("{}", encoding="utf-8")
    now = int(time.time())
    for epoch in (now, now - 200 * 86400, now - 201 * 86400):
        (tmp_path / f"{SENTINEL}.json.bak-identity-backfill-{epoch}"
         ).write_text("{}", encoding="utf-8")
    with caplog.at_level(logging.INFO):
        result = run_backfill_backup_retention([str(source)])
    assert len(result["purged"]) == 2
    lines = _info_lines(caplog, "backfill backup retention purged=")
    assert len(lines) == 1
    assert "purged=2 kept=1 scanned=3" in lines[0]
    assert "reasons=age:2,count:0" in lines[0]
    assert "duration_ms=" in lines[0]
    _assert_no_leak_in_info(caplog, SENTINEL, str(tmp_path))
    caplog.clear()
    with caplog.at_level(logging.INFO):
        again = run_backfill_backup_retention([str(source)])
    assert again["purged"] == []
    assert _info_lines(caplog, "backfill backup retention") == []


def test_backup_retention_info_survives_unrelated_warning(
        tmp_path, caplog, monkeypatch):
    """CI shard8 回归：泄漏后台线程的 identity WARNING（带注册表
    全路径）串入 caplog 窗口，不得误伤 counts-only INFO 断言；
    同一路径若打进 INFO 则必须被抓（负对照，防断言降格）。"""
    for env in ("JARVIS_BACKFILL_BACKUP_RETENTION",
                "JARVIS_BACKFILL_BACKUP_RETENTION_DAYS",
                "JARVIS_BACKFILL_BACKUP_RETENTION_MAX_COUNT"):
        monkeypatch.delenv(env, raising=False)
    source = tmp_path / f"{SENTINEL}.json"
    source.write_text("{}", encoding="utf-8")
    now = int(time.time())
    for epoch in (now, now - 200 * 86400):
        (tmp_path / f"{SENTINEL}.json.bak-identity-backfill-{epoch}"
         ).write_text("{}", encoding="utf-8")
    registry = tmp_path / "data" / "config" / "human_identities.json"
    with caplog.at_level(logging.INFO):
        logging.getLogger("jarvis.kernel.identity").warning(
            "human identity registry %r is NOT authenticated", str(registry))
        result = run_backfill_backup_retention([str(source)])
    assert len(result["purged"]) == 1
    assert len(_info_lines(caplog, "backfill backup retention purged=")) == 1
    _assert_no_leak_in_info(caplog, SENTINEL, str(tmp_path))
    # 负对照：路径进 INFO 必须红。
    with caplog.at_level(logging.INFO):
        logging.getLogger("src.workbench.identity_startup").info(
            "leaked %s", str(registry))
    with pytest.raises(AssertionError):
        _assert_no_leak_in_info(caplog, str(tmp_path))


class _FakeSkillStore:
    def __init__(self, path, record):
        self.path = str(path)
        self.record = record

    def list_records(self):
        return [self.record]

    def set_metadata(self, skill_id, updates):
        self.record["metadata"].update(updates)
        return self.record


def test_shingle_backfill_info_counts_only(tmp_path, caplog, monkeypatch):
    monkeypatch.delenv("JARVIS_SKILL_DRAFT_SHINGLE_BACKFILL",
                       raising=False)
    monkeypatch.setattr(skill_draft_auto, "_audit", lambda event: None)
    evidence = f"月度对账报表已产出 {SENTINEL} 全月流水逐笔核对差异"
    record = {
        "id": SENTINEL,
        "content": f"1. 评估摘要：{evidence}",
        "metadata": {
            "origin": "skill_learn",
            "review_evidence_fingerprints":
                evidence_fingerprints([evidence]),
        },
    }
    store_path = tmp_path / "skills.json"
    store_path.write_text("{}", encoding="utf-8")
    store = _FakeSkillStore(store_path, record)
    with caplog.at_level(logging.INFO):
        result = backfill_evidence_shingles(store)
    assert result["updated"] == 1
    lines = _info_lines(caplog, "skill_draft shingle backfill updated=")
    assert len(lines) == 1
    assert "updated=1 partial=0 scanned=1" in lines[0]
    assert "duration_ms=" in lines[0]
    _assert_no_leak_in_info(caplog, SENTINEL, str(tmp_path))
    caplog.clear()
    with caplog.at_level(logging.INFO):
        again = backfill_evidence_shingles(store)  # 幂等零更新
    assert again["updated"] == 0
    assert _info_lines(caplog, "shingle backfill") == []


# ----------------------------------------------------------------------
# p2：console 通道可见性。WARNING+ 全放行（旧行为）；INFO 只放行
# o 批低频成功行白名单；其余 INFO（access 等）仍只进文件防刷屏。
# ----------------------------------------------------------------------

import io as _io  # noqa: E402

from src.logging_config import (  # noqa: E402
    DEFAULT_LOG_CONFIG,
    ConsoleVisibilityFilter,
    RedactingFormatter,
    load_uvicorn_log_config,
)

_ALLOWLISTED = [
    ("src.permission_center.claim_sweeper",
     "approval claim sweep released=%d purged=%d"),
    ("src.permission_center.claim_sweeper",
     "approval claim sweep audit_over_cap=%d"),
    ("src.permission_center.claim_sweeper",
     "approval claim sweeper started interval_s=%.1f"),
    ("src.workbench.identity_startup",
     "identity backfill: %d record(s) converged"),
    ("src.workbench.identity_startup",
     "backfill backup retention purged=%d kept=%d"),
    ("src.gateway.skill_draft_auto",
     "skill_draft shingle backfill updated=%d partial=%d"),
]


def _record(name, level, msg):
    return logging.LogRecord(name, level, __file__, 1, msg, (), None)


def test_console_filter_allowlist_and_warning():
    f = ConsoleVisibilityFilter()
    for name, msg in _ALLOWLISTED:
        assert f.filter(_record(name, logging.INFO, msg)), (name, msg)
    # WARNING+ 任意 logger 全放行（旧行为不变）
    assert f.filter(_record("uvicorn.access", logging.WARNING, "x"))
    assert f.filter(_record("anything", logging.ERROR, "x"))
    # 其余 INFO 不进 console：access 刷屏源、同 logger 非白名单行、
    # 他 logger 冒用白名单前缀、DEBUG 白名单行
    assert not f.filter(_record("uvicorn.access", logging.INFO, "GET / 200"))
    assert not f.filter(_record(
        "src.permission_center.claim_sweeper", logging.INFO,
        f"debug dump {SENTINEL}"))
    assert not f.filter(_record(
        "src.evil", logging.INFO, "approval claim sweep released=1"))
    name, msg = _ALLOWLISTED[0]
    assert not f.filter(_record(name, logging.DEBUG, msg))


def test_console_handler_channel_and_redaction():
    stream = _io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setLevel(logging.INFO)
    handler.addFilter(ConsoleVisibilityFilter())
    handler.setFormatter(RedactingFormatter(format="%(message)s"))
    handler.handle(_record(
        "src.permission_center.claim_sweeper", logging.INFO,
        "approval claim sweep released=1 purged=0"))
    handler.handle(_record(
        "uvicorn.access", logging.INFO, f"GET /x {SENTINEL}"))
    handler.handle(_record(
        "src.gateway", logging.WARNING,
        r"failed at C:\Users\someone\secret\file.txt"))
    out = stream.getvalue()
    assert "approval claim sweep released=1" in out
    assert SENTINEL not in out  # 非白名单 INFO 不进 console
    assert r"C:\Users\someone" not in out  # console 同样脱敏
    assert "failed at" in out


def test_logging_yaml_console_wiring():
    config = load_uvicorn_log_config(DEFAULT_LOG_CONFIG)
    console = config["handlers"]["console"]
    assert console["level"] == "INFO"
    assert console["filters"] == ["console_visibility", "correlation"]
    assert config["filters"]["console_visibility"]["()"] == (
        "src.logging_config.ConsoleVisibilityFilter")
    assert config["root"]["handlers"] == [
        "console", "app_file", "structured_file", "error_file"]
    # 文件通道不变：INFO 全量进轮转文件
    assert config["handlers"]["app_file"]["level"] == "INFO"


def test_old_installed_console_config_upgraded(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("JARVIS_LOG_DIR", raising=False)
    old = tmp_path / "logging.yaml"
    old.write_text(
        "version: 1\n"
        "disable_existing_loggers: false\n"
        "formatters:\n"
        "  text:\n"
        "    format: '%(message)s'\n"
        "handlers:\n"
        "  console:\n"
        "    class: logging.StreamHandler\n"
        "    level: WARNING\n"
        "    formatter: text\n"
        "    stream: ext://sys.stdout\n"
        "root:\n"
        "  level: INFO\n"
        "  handlers: [console]\n",
        encoding="utf-8")
    config = load_uvicorn_log_config(old)
    assert config["handlers"]["console"]["level"] == "INFO"
    assert config["handlers"]["console"]["filters"] == [
        "console_visibility", "correlation"]
    assert "console_visibility" in config["filters"]


def test_user_customized_console_config_untouched(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("JARVIS_LOG_DIR", raising=False)
    for level, extra in (("ERROR", ""), ("WARNING", "    filters: [mine]\n")):
        path = tmp_path / "logging.yaml"
        path.write_text(
            "version: 1\n"
            "handlers:\n"
            "  console:\n"
            "    class: logging.StreamHandler\n"
            f"    level: {level}\n"
            f"{extra}"
            "    stream: ext://sys.stdout\n"
            "filters:\n"
            "  mine:\n"
            "    (): src.logging_config.ConsoleVisibilityFilter\n"
            "root:\n"
            "  level: INFO\n"
            "  handlers: [console]\n",
            encoding="utf-8")
        config = load_uvicorn_log_config(path)
        assert config["handlers"]["console"]["level"] == level
        if extra:
            assert config["handlers"]["console"]["filters"] == [
                "mine", "correlation"]  # user filter kept, correlation appended
