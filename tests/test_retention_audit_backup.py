"""审计表 + 回填备份保留策略负测（n-retention）。

审计：只删过保留期行、未过期行上限再小也不删（over_cap 只
观测）、限批、双实例并发不双删、清理审计可追溯且脱敏、
env 关/下限/误设、sweeper 一轮并入且失败互不拖垮。
备份：最新永不删、7 天宽限永不删、age/count 两理由、只认
backfill tag、symlink 跳过、dry_run、双实例不双计、env
关/下限、清理审计留痕。真实实现（临时库/临时目录）。
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from src.permission_center import claim_sweeper
from src.permission_center.claim_sweeper import ClaimSweeper
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore
from src.workbench import identity_startup
from src.workbench.agent_identity import prune_backfill_backups

SENTINEL = "sentinel-detail-must-not-leak"
NOW = datetime.now(timezone.utc)


def _iso(days_ago=0.0):
    return (NOW - timedelta(days=days_ago)).isoformat()


@pytest.fixture
def svc(tmp_path):
    return PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "perm.db")),
        agent_exists=lambda agent_id: agent_id in ("bot1", "bot2"))


def _seed_audit(svc, days_ago, kind="approval_decided",
                detail=None):
    event_id = uuid.uuid4().hex
    conn = sqlite3.connect(svc.store.db_path)
    conn.execute(
        "INSERT INTO audit_events(audit_event_id,ts,actor,agent_id,"
        "kind,detail) VALUES(?,?,?,?,?,?)",
        (event_id, _iso(days_ago), "hughes", "bot1", kind,
         json.dumps(detail or {"note": SENTINEL})))
    conn.commit()
    conn.close()
    return event_id


def _audit_ids(svc):
    conn = sqlite3.connect(svc.store.db_path)
    rows = conn.execute(
        "SELECT audit_event_id FROM audit_events").fetchall()
    conn.close()
    return {r[0] for r in rows}


def _purge_events(svc, kind):
    return [a for a in svc.list_audit(limit=500)
            if a["kind"] == kind]


# -- 审计表保留 ----------------------------------------------------


def test_audit_purge_only_expired(svc):
    old = {_seed_audit(svc, 200), _seed_audit(svc, 181)}
    keep = {_seed_audit(svc, 179), _seed_audit(svc, 1),
            _seed_audit(svc, 0)}
    result = svc.purge_audit_events(retention_days=180)
    assert {p["audit_event_id"] for p in result["purged"]} == old
    assert all(p["reason"] == "age" for p in result["purged"])
    # 未过期行 + 本轮清理审计事件在位
    assert keep <= _audit_ids(svc)
    assert not (old & _audit_ids(svc))


def test_audit_cap_never_deletes_unexpired(svc):
    keep = {_seed_audit(svc, d) for d in (0, 1, 30, 179)}
    result = svc.purge_audit_events(retention_days=180, max_rows=1)
    assert result["purged"] == []
    assert result["remaining"] == 4
    assert result["over_cap"] == 3  # 只观测，不授权删未过期行
    assert _audit_ids(svc) == keep


def test_audit_purge_limit_batches(svc):
    for _ in range(5):
        _seed_audit(svc, 365)
    first = svc.purge_audit_events(retention_days=180, limit=2)
    assert len(first["purged"]) == 2
    second = svc.purge_audit_events(retention_days=180, limit=2)
    assert len(second["purged"]) == 2
    third = svc.purge_audit_events(retention_days=180, limit=2)
    assert len(third["purged"]) == 1


def test_audit_purge_concurrent_no_double_delete(svc):
    seeded = {_seed_audit(svc, 365) for _ in range(40)}
    services = [
        PermissionCenterService(
            store=PermissionCenterStore(svc.store.db_path),
            agent_exists=lambda agent_id: True)
        for _ in range(2)]
    results, errors = [], []

    def run(service):
        try:
            outcome = service.purge_audit_events(
                retention_days=180, limit=200)
            results.append(
                {p["audit_event_id"] for p in outcome["purged"]})
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=run, args=(s,))
               for s in services]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    assert results[0] & results[1] == set()  # 不双删
    assert results[0] | results[1] == seeded
    assert not (seeded & _audit_ids(svc))


def test_audit_purge_traceable_and_redacted(svc):
    old = {_seed_audit(svc, 200, kind="approval_decided"),
           _seed_audit(svc, 300, kind="profile_updated")}
    svc.purge_audit_events(retention_days=180, max_rows=100000)
    events = _purge_events(svc, "audit_retention_purged")
    assert len(events) == 1
    detail = events[0]["detail"]
    assert set(detail["audit_event_ids"]) == old
    assert detail["kinds"] == {"approval_decided": 1,
                                "profile_updated": 1}
    assert detail["retention_days"] == 180
    assert detail["oldest_ts"] < detail["newest_ts"]
    # 脱敏：被删行 detail 原文绝不进清理审计
    assert SENTINEL not in json.dumps(detail)


def test_audit_env_floors_and_off(svc, monkeypatch):
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_DAYS", "0")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MAX_ROWS", "1")
    assert claim_sweeper.audit_retention_days() == 30.0
    assert claim_sweeper.audit_retention_max_rows() == 1000
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_DAYS", "bogus")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MAX_ROWS", "bogus")
    assert claim_sweeper.audit_retention_days() == 180.0
    assert claim_sweeper.audit_retention_max_rows() == 100000
    monkeypatch.delenv("JARVIS_AUDIT_RETENTION_DAYS")
    monkeypatch.delenv("JARVIS_AUDIT_RETENTION_MAX_ROWS")
    assert claim_sweeper.audit_retention_days() == 180.0
    # off：sweeper 不清审计（过期行也在位）
    old = _seed_audit(svc, 365)
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION", "off")
    result = ClaimSweeper(svc).sweep_once()
    assert result["audit_purged"] == 0
    assert old in _audit_ids(svc)


def test_sweeper_purges_audit_and_failure_isolated(svc, monkeypatch):
    old = _seed_audit(svc, 365)
    keep = _seed_audit(svc, 1)
    result = ClaimSweeper(svc).sweep_once()
    assert result["audit_purged"] == 1
    assert old not in _audit_ids(svc)
    assert keep in _audit_ids(svc)
    # 审计清理失败只记类型，不拖垮对账与 claim 清理
    def boom(**kwargs):
        raise RuntimeError(SENTINEL)
    monkeypatch.setattr(svc, "purge_audit_events", boom)
    result = ClaimSweeper(svc).sweep_once()
    assert result["audit_purge_error"] == "RuntimeError"
    assert SENTINEL not in json.dumps(result)
    assert "released" in result and "purged" in result


# -- 回填备份保留 --------------------------------------------------


def _make_backup(tmp_path, source_name, tag, days_ago, seq=None):
    epoch = int(time.time() - days_ago * 86400)
    name = f"{source_name}.bak-{tag}-{epoch}"
    if seq is not None:
        name += f"-{seq}"
    path = tmp_path / name
    path.write_text("backup-body", encoding="utf-8")
    return path


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "jarvis_skills.json"
    path.write_text("{}", encoding="utf-8")
    return str(path)


def test_backup_latest_never_deleted(tmp_path, source):
    only = _make_backup(tmp_path, "jarvis_skills.json",
                        "shingle-backfill", days_ago=1000)
    result = prune_backfill_backups([source], retention_days=90,
                                    max_count=1)
    assert result["purged"] == []
    assert only.exists()


def test_backup_age_and_count_and_grace(tmp_path, source):
    latest = _make_backup(tmp_path, "jarvis_skills.json",
                          "shingle-backfill", days_ago=1)
    grace = _make_backup(tmp_path, "jarvis_skills.json",
                         "shingle-backfill", days_ago=3)
    count_drop = _make_backup(tmp_path, "jarvis_skills.json",
                              "shingle-backfill", days_ago=30)
    age_drop = _make_backup(tmp_path, "jarvis_skills.json",
                            "shingle-backfill", days_ago=200)
    result = prune_backfill_backups([source], retention_days=90,
                                    max_count=2)
    purged = {p["name"]: p["reason"] for p in result["purged"]}
    assert purged == {count_drop.name: "count",
                      age_drop.name: "age"}
    assert latest.exists() and grace.exists()  # 最新+宽限永不删
    assert not count_drop.exists() and not age_drop.exists()


def test_backup_only_backfill_tag_and_no_symlink(tmp_path, source):
    _make_backup(tmp_path, "jarvis_skills.json",
                 "shingle-backfill", days_ago=1)
    user_bak = _make_backup(tmp_path, "jarvis_skills.json",
                            "manual", days_ago=1000)
    other = _make_backup(tmp_path, "other.json",
                         "identity-backfill", days_ago=1000)
    target = tmp_path / "target.bin"
    target.write_text("x", encoding="utf-8")
    epoch = int(time.time() - 1000 * 86400)
    link = tmp_path / f"jarvis_skills.json.bak-shingle-backfill-{epoch}"
    link.symlink_to(target)
    result = prune_backfill_backups([source], retention_days=90,
                                    max_count=1)
    assert result["purged"] == []
    assert user_bak.exists() and other.exists()
    assert link.is_symlink() and target.exists()


def test_backup_groups_independent(tmp_path, source):
    # 两个 tag 各自保最新：identity 组最新不因 shingle 组被删
    shingle_latest = _make_backup(tmp_path, "jarvis_skills.json",
                                  "shingle-backfill", days_ago=1)
    identity_latest = _make_backup(tmp_path, "jarvis_skills.json",
                                   "identity-backfill",
                                   days_ago=1000)
    identity_old = _make_backup(tmp_path, "jarvis_skills.json",
                                "identity-backfill", days_ago=1001)
    result = prune_backfill_backups([source], retention_days=90,
                                    max_count=5)
    assert [p["name"] for p in result["purged"]] == [
        identity_old.name]
    assert shingle_latest.exists() and identity_latest.exists()


def test_backup_dry_run_and_double_prune(tmp_path, source):
    _make_backup(tmp_path, "jarvis_skills.json",
                 "shingle-backfill", days_ago=1)
    old = _make_backup(tmp_path, "jarvis_skills.json",
                       "shingle-backfill", days_ago=200)
    dry = prune_backfill_backups([source], dry_run=True)
    assert len(dry["purged"]) == 1 and old.exists()
    first = prune_backfill_backups([source])
    second = prune_backfill_backups([source])
    assert len(first["purged"]) == 1
    assert second["purged"] == [] and second["errors"] == []


def test_backup_concurrent_no_double_count(tmp_path, source):
    _make_backup(tmp_path, "jarvis_skills.json",
                 "shingle-backfill", days_ago=1)
    for days in (200, 201, 202, 203):
        _make_backup(tmp_path, "jarvis_skills.json",
                     "shingle-backfill", days_ago=days)
    results, errors = [], []

    def run():
        try:
            results.append(prune_backfill_backups([source]))
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=run) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    names = [p["name"] for r in results for p in r["purged"]]
    assert len(names) == len(set(names)) == 4  # 不双计
    assert all(r["errors"] == [] for r in results)


def test_backup_env_floors_off_and_audit(svc, tmp_path, source,
                                         monkeypatch):
    monkeypatch.setenv("JARVIS_BACKFILL_BACKUP_RETENTION_DAYS", "0")
    monkeypatch.setenv(
        "JARVIS_BACKFILL_BACKUP_RETENTION_MAX_COUNT", "0")
    assert identity_startup.backfill_backup_retention_days() == 7.0
    assert identity_startup.backfill_backup_retention_max_count() == 1
    monkeypatch.setenv("JARVIS_BACKFILL_BACKUP_RETENTION_DAYS",
                       "bogus")
    monkeypatch.setenv(
        "JARVIS_BACKFILL_BACKUP_RETENTION_MAX_COUNT", "bogus")
    assert identity_startup.backfill_backup_retention_days() == 90.0
    assert identity_startup.backfill_backup_retention_max_count() == 5
    monkeypatch.delenv("JARVIS_BACKFILL_BACKUP_RETENTION_DAYS")
    monkeypatch.delenv("JARVIS_BACKFILL_BACKUP_RETENTION_MAX_COUNT")
    _make_backup(tmp_path, "jarvis_skills.json",
                 "shingle-backfill", days_ago=1)
    old = _make_backup(tmp_path, "jarvis_skills.json",
                       "shingle-backfill", days_ago=200)
    monkeypatch.setenv("JARVIS_BACKFILL_BACKUP_RETENTION", "off")
    off = identity_startup.run_backfill_backup_retention([source])
    assert off["enabled"] is False and old.exists()
    monkeypatch.delenv("JARVIS_BACKFILL_BACKUP_RETENTION")
    result = identity_startup.run_backfill_backup_retention([source])
    assert [p["name"] for p in result["purged"]] == [old.name]
    assert not old.exists()
    # 清理留痕：记审计，只记 basename/理由/参数
    svc.record_backfill_backup_purge(
        result["purged"], result["retention_days"],
        result["max_count"])
    events = _purge_events(svc, "backfill_backup_retention_purged")
    assert len(events) == 1
    detail = events[0]["detail"]
    assert detail["files"] == [old.name]
    assert detail["reasons"] == {"age": 1}
    assert str(tmp_path) not in json.dumps(detail)
