"""claim 终态行保留策略 + sweeper 全入口装配负测（claim-retention）。

覆盖：只删已终态且过保留期行（claimed/待批/在途 finalized 永不
删）；总量上限删最旧终态行；限批；删行不复活批准、清理后重复
finalize 仍 fail-closed；双实例并发不双删/不双 finalize；审计
可追溯且明文不入审计/日志；sweeper 一轮对账+清理、保留 env
关/下限、清理失败不拖垮对账；runtime_gate 与 gateway api 两
入口装配同一 sweeper、换库重绑。真实实现（临时库）。
"""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from src.permission_center import claim_sweeper, runtime_gate
from src.permission_center.claim_sweeper import ClaimSweeper
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore

SECRET = "retention-secret-sentinel-9f3a"
NOW = datetime.now(timezone.utc)


def _iso(days_ago=0.0, seconds=0.0):
    return (NOW - timedelta(days=days_ago, seconds=seconds)).isoformat()


@pytest.fixture
def svc(tmp_path):
    return PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "perm.db")),
        agent_exists=lambda agent_id: agent_id in ("bot1", "bot2"))


def _seed(svc, state, *, terminal_days_ago=None, expires_days_ago=None,
          request_status="approved", consumed=True):
    """直插一条 request+claim，时间可控。返回 (request_id, claim_id)。"""
    request_id, claim_id = uuid.uuid4().hex, uuid.uuid4().hex
    claimed_at = _iso(days_ago=(terminal_days_ago or 0) + 1)
    terminal_at = (_iso(days_ago=terminal_days_ago)
                   if terminal_days_ago is not None else None)
    expires_at = (_iso(days_ago=expires_days_ago)
                  if expires_days_ago is not None
                  else _iso(seconds=-3600))  # 默认窗内（未来）
    conn = sqlite3.connect(svc.store.db_path)
    conn.execute(
        "INSERT INTO approval_requests(request_id,agent_id,category,"
        "action,operation_type,title,detail,status,created_at,"
        "consumed_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
        (request_id, "bot1", "vault", "use", "vault_use", "t",
         SECRET, request_status, claimed_at,
         claimed_at if consumed else None))
    conn.execute(
        "INSERT INTO approval_claims(claim_id,request_id,agent_id,kind,"
        "state,claimed_at,expires_at,consumed_at,finalized_at,"
        "released_at,completed_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (claim_id, request_id, "bot1", "vault", state, claimed_at,
         expires_at, claimed_at,
         terminal_at if state in ("finalized", "completed") else None,
         terminal_at if state == "released" else None,
         terminal_at if state == "completed" else None))
    conn.commit()
    conn.close()
    return request_id, claim_id


def _claim_ids(svc):
    return {c["claim_id"] for c in svc.store.list_claims()}


def test_purge_only_terminal_and_expired(svc):
    keep = {}
    keep["claimed_expired"] = _seed(
        svc, "claimed", terminal_days_ago=90, expires_days_ago=90)[1]
    keep["claimed_fresh"] = _seed(svc, "claimed")[1]
    # finalized 执行窗内（在途）：终态时刻再旧也不删
    keep["finalized_in_window"] = _seed(
        svc, "finalized", terminal_days_ago=90)[1]
    keep["finalized_recent"] = _seed(
        svc, "finalized", terminal_days_ago=1, expires_days_ago=1)[1]
    keep["completed_recent"] = _seed(
        svc, "completed", terminal_days_ago=1)[1]
    keep["released_recent"] = _seed(
        svc, "released", terminal_days_ago=1)[1]
    drop = {
        "finalized_old": _seed(
            svc, "finalized", terminal_days_ago=40,
            expires_days_ago=40)[1],
        "completed_old": _seed(
            svc, "completed", terminal_days_ago=40)[1],
        "released_old": _seed(
            svc, "released", terminal_days_ago=40)[1],
    }
    purged = svc.purge_terminal_claims(retention_days=30, max_rows=10000)
    assert {p["claim_id"] for p in purged} == set(drop.values())
    assert all(p["reason"] == "age" for p in purged)
    assert _claim_ids(svc) == set(keep.values())


def test_purge_never_touches_pending_approval(svc):
    request_id, claim_id = _seed(
        svc, "claimed", terminal_days_ago=90, expires_days_ago=90,
        request_status="pending", consumed=False)
    _seed(svc, "completed", terminal_days_ago=90)
    purged = svc.purge_terminal_claims(retention_days=30, max_rows=0)
    assert claim_id not in {p["claim_id"] for p in purged}
    assert claim_id in _claim_ids(svc)
    req = svc.store.get_request(request_id)
    assert req["status"] == "pending" and req["consumed_at"] is None


def test_purge_cap_deletes_oldest_terminal_only(svc):
    ids = [_seed(svc, "completed", terminal_days_ago=d)[1]
           for d in (5, 4, 3, 2, 1)]  # 旧 -> 新
    claimed = _seed(svc, "claimed", terminal_days_ago=90,
                    expires_days_ago=90)[1]
    in_window = _seed(svc, "finalized", terminal_days_ago=90)[1]
    purged = svc.purge_terminal_claims(retention_days=3650, max_rows=2)
    assert [p["claim_id"] for p in purged] == ids[:3]
    assert all(p["reason"] == "cap" for p in purged)
    assert _claim_ids(svc) == {ids[3], ids[4], claimed, in_window}
    # 已在上限内：再清无动作
    assert svc.purge_terminal_claims(
        retention_days=3650, max_rows=2) == []


def test_purge_limit_batches(svc):
    for d in range(40, 45):
        _seed(svc, "completed", terminal_days_ago=d)
    assert len(svc.purge_terminal_claims(
        retention_days=30, limit=2)) == 2
    assert len(svc.purge_terminal_claims(
        retention_days=30, limit=2)) == 2
    assert len(svc.purge_terminal_claims(
        retention_days=30, limit=2)) == 1
    assert svc.store.count_terminal_claims() == 0


def _approved_claim(svc):
    req = svc.create_approval_request(
        "bot1", "use vault", category="vault", action="use",
        operation_type="vault_use")
    svc.decide_approval_request(
        req["request_id"], approve=True, decided_by="hughes")
    claimed = svc.claim_approved_request(
        "bot1", "vault", "use", "vault_use", kind="vault")
    assert claimed is not None
    return req["request_id"], claimed["claim_id"]


def test_purge_does_not_resurrect_approval(svc):
    request_id, claim_id = _approved_claim(svc)
    assert svc.finalize_approval_claims([claim_id], agent_id="bot1")
    assert svc.complete_approval_claims([claim_id], agent_id="bot1")
    conn = sqlite3.connect(svc.store.db_path)
    conn.execute(
        "UPDATE approval_claims SET completed_at=?,finalized_at=? "
        "WHERE claim_id=?", (_iso(days_ago=40), _iso(days_ago=40),
                            claim_id))
    conn.commit()
    conn.close()
    purged = svc.purge_terminal_claims(retention_days=30)
    assert [p["claim_id"] for p in purged] == [claim_id]
    # 批准仍已消费：不可再 claim、不可再 consume
    assert svc.claim_approved_request(
        "bot1", "vault", "use", "vault_use", kind="vault") is None
    assert svc.consume_approved_request(
        "bot1", "vault", "use", "vault_use") is None
    assert svc.store.get_request(request_id)["consumed_at"] is not None


def test_refinalize_after_purge_still_fail_closed(svc):
    _, claim_id = _seed(svc, "finalized", terminal_days_ago=40,
                        expires_days_ago=40)
    assert len(svc.purge_terminal_claims(retention_days=30)) == 1
    result = svc.finalize_approval_claims_detailed(
        [claim_id], agent_id="bot1")
    assert result["ok"] is False
    assert result["outcome"] == "missing"  # 绝不授权第二次执行


def test_dual_instance_purge_no_double_delete(svc, tmp_path):
    ids = {_seed(svc, "completed", terminal_days_ago=40 + i)[1]
           for i in range(20)}
    other = PermissionCenterService(
        store=PermissionCenterStore(svc.store.db_path),
        agent_exists=lambda agent_id: True)
    results, errors = [], []

    def run(service):
        try:
            results.append(service.purge_terminal_claims(
                retention_days=30, limit=20))
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=run, args=(s,))
               for s in (svc, other)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
    assert not errors
    purged_ids = [p["claim_id"] for batch in results for p in batch]
    assert len(purged_ids) == 20
    assert set(purged_ids) == ids  # 无双删、无漏删
    assert svc.store.count_terminal_claims() == 0


def test_dual_instance_finalize_only_one_wins(svc):
    _, claim_id = _approved_claim(svc)
    other = PermissionCenterService(
        store=PermissionCenterStore(svc.store.db_path),
        agent_exists=lambda agent_id: True)
    outcomes = []

    def run(service):
        outcomes.append(service.finalize_approval_claims(
            [claim_id], agent_id="bot1"))

    threads = [threading.Thread(target=run, args=(s,))
               for s in (svc, other)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
    assert sorted(outcomes) == [False, True]
    # 在途 finalized（窗内）并发清理也删不掉
    assert svc.purge_terminal_claims(
        retention_days=0, max_rows=0) == []
    assert claim_id in _claim_ids(svc)


def test_purge_audit_traceable_no_plaintext(svc, caplog):
    _, claim_id = _seed(svc, "completed", terminal_days_ago=40)
    with caplog.at_level(logging.DEBUG):
        result = ClaimSweeper(svc).sweep_once()
    assert result["purged"] == 1
    audits = [a for a in svc.list_audit(limit=50)
              if a["kind"] == "approval_claim_retention_purged"]
    assert len(audits) == 1
    detail = audits[0]["detail"]
    if isinstance(detail, str):
        detail = json.loads(detail)
    assert detail["claim_ids"] == [claim_id]
    assert detail["states"] == {"completed": 1}
    assert SECRET not in json.dumps(audits)
    assert SECRET not in caplog.text


def test_sweeper_reconcile_and_purge_same_round(svc, monkeypatch):
    _, claimed_id = _seed(svc, "claimed", terminal_days_ago=1,
                          expires_days_ago=1)
    _, done_id = _seed(svc, "completed", terminal_days_ago=40)
    result = ClaimSweeper(svc).sweep_once()
    assert result["released"] == 1
    assert result["purged"] == 1
    assert done_id not in _claim_ids(svc)
    # released 刚发生，保留期内不删
    assert claimed_id in _claim_ids(svc)
    # 保留清理 env 关：对账照跑、清理不跑
    _, claimed2 = _seed(svc, "claimed", terminal_days_ago=1,
                        expires_days_ago=1)
    _, done2 = _seed(svc, "completed", terminal_days_ago=40)
    monkeypatch.setenv("JARVIS_CLAIM_RETENTION", "off")
    result = ClaimSweeper(svc).sweep_once()
    assert result["released"] == 1 and result["purged"] == 0
    assert done2 in _claim_ids(svc) and claimed2 in _claim_ids(svc)


def test_retention_env_floors(monkeypatch):
    monkeypatch.setenv("JARVIS_CLAIM_RETENTION_DAYS", "0")
    monkeypatch.setenv("JARVIS_CLAIM_RETENTION_MAX_ROWS", "1")
    assert claim_sweeper.retention_days() == 1.0
    assert claim_sweeper.retention_max_rows() == 100
    monkeypatch.setenv("JARVIS_CLAIM_RETENTION_DAYS", "bogus")
    monkeypatch.setenv("JARVIS_CLAIM_RETENTION_MAX_ROWS", "bogus")
    assert claim_sweeper.retention_days() == 30.0
    assert claim_sweeper.retention_max_rows() == 10000


def test_purge_failure_does_not_break_reconcile(svc, monkeypatch):
    _seed(svc, "claimed", terminal_days_ago=1, expires_days_ago=1)

    def boom(**kwargs):
        raise RuntimeError(SECRET)

    monkeypatch.setattr(svc, "purge_terminal_claims", boom)
    result = ClaimSweeper(svc).sweep_once()
    assert result["released"] == 1
    assert result["purged"] == 0
    assert result["purge_error"] == "RuntimeError"  # 只记类型


def test_entrypoints_share_one_sweeper(tmp_path, monkeypatch):
    from src.gateway import permission_center_api as api

    db = str(tmp_path / "perm.db")
    monkeypatch.setenv("JARVIS_PERMISSION_CENTER_DB", db)
    monkeypatch.delenv("JARVIS_CLAIM_SWEEPER", raising=False)
    claim_sweeper.stop_claim_sweeper()
    runtime_gate._reset_gate_service()
    monkeypatch.setattr(api, "_service", None)
    try:
        # 纯 runtime 入口（不经 vault/api）也装配 sweeper
        gate_svc = runtime_gate.get_gate_service()
        first = claim_sweeper._sweeper
        assert first is not None and first.running
        assert gate_svc.store.db_path == db
        # gateway api 入口同 DB：同一 sweeper，不起第二线程
        api_svc = api.get_service()
        assert api_svc.store.db_path == db
        assert claim_sweeper._sweeper is first
        # 换 DB：停旧绑新，不钉死旧库
        monkeypatch.setenv(
            "JARVIS_PERMISSION_CENTER_DB", str(tmp_path / "perm2.db"))
        runtime_gate.get_gate_service()
        second = claim_sweeper._sweeper
        assert second is not None and second is not first
        assert second.running and not first.running
    finally:
        claim_sweeper.stop_claim_sweeper()
        runtime_gate._reset_gate_service()
        monkeypatch.setattr(api, "_service", None)
