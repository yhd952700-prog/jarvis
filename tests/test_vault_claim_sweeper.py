"""保险库 claim 后台 sweeper + finalize at-most-once 负测。

覆盖：无流量过期 claimed 定期回收且批准复用；finalized/completed
绝不回收；重复 finalize 不授权第二次执行、不烧不丢；租约过期
finalize fail-closed；双 store 实例并发 finalize/claim 只一胜；
批量全有全无/重复 id 去重；sweeper 限批/线程/env 关闭/异常续跑；
未批/跨员工/跨条目/跨 Space/锁定 fail-closed；明文不入审计/日志。
真实实现（临时库），只替身员工 Space 查询。
"""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
import time
import uuid

import pytest

from src.ai import vault_runtime
from src.gateway import vault
from src.permission_center.claim_sweeper import ClaimSweeper
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore
from src.security.secret_store import LocalEncryptedSecretStore

SECRET = "Sweeper-Secret-9x7!"


@pytest.fixture
def env(tmp_path, monkeypatch):
    store = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    monkeypatch.setattr(vault, "_get_store", lambda: store)
    svc = PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "perm.db")),
        agent_exists=lambda agent_id: agent_id in ("bot1", "bot2"))
    monkeypatch.setattr(vault, "_approval_service", lambda: svc)
    spaces = {"bot1": "space-a", "bot2": "space-a"}
    monkeypatch.setattr(
        vault, "_agent_space_id",
        lambda agent_id: spaces.get(agent_id, ""))
    audits = []
    monkeypatch.setattr(
        vault, "_audit",
        lambda action, *, principal_id, details: audits.append(
            {"action": action, "principal_id": principal_id,
             "details": details}))
    entries = {}
    for label in ("a", "b", "c"):
        entry_id = uuid.uuid4().hex
        entry = {"id": entry_id, "type": "login", "label": label,
                 "fields": {"username": "kingye", "password": SECRET},
                 "created_at": vault._now_iso(),
                 "updated_at": vault._now_iso()}
        store.set(vault._store_key(entry_id),
                  json.dumps(entry, ensure_ascii=False))
        entries[label] = entry_id
    return {"store": store, "svc": svc, "spaces": spaces,
            "audits": audits, "tmp": tmp_path,
            "entry": entries["a"], "entry_b": entries["b"],
            "entry_c": entries["c"]}


def _approve(env, entry=None, agent_id="bot1"):
    req = vault.request_entry_use_internal(
        entry or env["entry"], agent_id)
    env["svc"].decide_approval_request(
        req["approval_request_id"], approve=True, decided_by="hughes")
    return req["approval_request_id"]


def _expire(env, state="claimed"):
    conn = sqlite3.connect(str(env["tmp"] / "perm.db"))
    conn.execute(
        "UPDATE approval_claims SET expires_at="
        "'2000-01-01T00:00:00+00:00' WHERE state=?", (state,))
    conn.commit()
    conn.close()


def _states(env):
    return {c["claim_id"]: c["state"]
            for c in env["svc"].store.list_claims()}


def test_sweeper_recovers_expired_claimed_without_traffic(env, caplog):
    request_id = _approve(env)
    claimed = vault.claim_entry_use(
        env["entry"], "bot1", space_id="space-a")
    _expire(env)  # 崩溃残留：此后无任何 claim/consume 流量
    with caplog.at_level(logging.DEBUG):
        result = ClaimSweeper(env["svc"]).sweep_once()
    assert result["released"] == 1
    assert _states(env)[claimed["claim_id"]] == "released"
    assert env["svc"].store.get_request(request_id)["consumed_at"] is None
    assert SECRET not in caplog.text
    assert SECRET not in json.dumps(env["audits"])
    assert SECRET not in json.dumps(
        env["svc"].list_audit(limit=50), ensure_ascii=False)
    # 批准复用同单，不烧不丢
    again = vault.claim_entry_use(env["entry"], "bot1", space_id="space-a")
    assert again["approval_request_id"] == request_id
    assert env["svc"].finalize_approval_claims(
        [again["claim_id"]], agent_id="bot1") is True


def test_sweeper_never_recovers_finalized_or_completed(env):
    request_id = _approve(env)
    claimed = vault.claim_entry_use(
        env["entry"], "bot1", space_id="space-a")
    assert env["svc"].finalize_approval_claims(
        [claimed["claim_id"]], agent_id="bot1") is True
    consumed_at = env["svc"].store.get_request(request_id)["consumed_at"]
    _expire(env, state="finalized")  # 执行窗过期（可能已执行/崩溃）
    result = ClaimSweeper(env["svc"]).sweep_once()
    assert result["released"] == 0
    assert result["finalized_expired"] == 1
    assert _states(env)[claimed["claim_id"]] == "finalized"
    assert env["svc"].store.get_request(
        request_id)["consumed_at"] == consumed_at
    env["svc"].complete_approval_claims(
        [claimed["claim_id"]], agent_id="bot1")
    _expire(env, state="completed")
    assert ClaimSweeper(env["svc"]).sweep_once()["released"] == 0
    assert _states(env)[claimed["claim_id"]] == "completed"


def test_sweeper_thread_recovers_and_env_off(env, monkeypatch):
    _approve(env)
    claimed = vault.claim_entry_use(
        env["entry"], "bot1", space_id="space-a")
    _expire(env)
    monkeypatch.setenv("JARVIS_CLAIM_SWEEPER", "off")
    off = ClaimSweeper(env["svc"], interval_seconds=0.05)
    assert off.start() is False and not off.running
    monkeypatch.delenv("JARVIS_CLAIM_SWEEPER")
    sweeper = ClaimSweeper(env["svc"], interval_seconds=0.05)
    assert sweeper.start() is True
    assert sweeper.start() is False  # 幂等，不起第二线程
    try:
        deadline = time.time() + 5
        while time.time() < deadline and \
                _states(env)[claimed["claim_id"]] != "released":
            time.sleep(0.02)
        assert _states(env)[claimed["claim_id"]] == "released"
    finally:
        sweeper.stop()
    assert not sweeper.running


def test_sweeper_batch_limit(env):
    for entry in (env["entry"], env["entry_b"], env["entry_c"]):
        _approve(env, entry=entry)
        vault.claim_entry_use(entry, "bot1", space_id="space-a")
    _expire(env)
    sweeper = ClaimSweeper(env["svc"], batch_limit=2, max_rounds=1)
    assert sweeper.sweep_once()["released"] == 2
    assert sweeper.sweep_once()["released"] == 1
    assert sweeper.sweep_once()["released"] == 0


def test_sweeper_thread_survives_sweep_exception():
    calls = {"n": 0}

    class FlakyStore:
        @staticmethod
        def count_expired_finalized():
            return 0

    class FlakyService:
        store = FlakyStore()

        @staticmethod
        def reconcile_expired_claims(limit=None):
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("boom")
            return []

    sweeper = ClaimSweeper(FlakyService(), interval_seconds=0.05)
    assert sweeper.start() is True
    try:
        deadline = time.time() + 5
        while time.time() < deadline and sweeper.sweep_count < 1:
            time.sleep(0.02)
        assert sweeper.sweep_count >= 1  # 异常后下一轮继续
        assert calls["n"] >= 2
    finally:
        sweeper.stop()


def test_repeat_finalize_at_most_once_not_burn_not_lose(env):
    request_id = _approve(env)
    claimed = vault.claim_entry_use(
        env["entry"], "bot1", space_id="space-a")
    cid = claimed["claim_id"]
    assert env["svc"].finalize_approval_claims(
        [cid], agent_id="bot1") is True
    consumed_at = env["svc"].store.get_request(request_id)["consumed_at"]
    again = env["svc"].finalize_approval_claims_detailed(
        [cid], agent_id="bot1")
    assert again["ok"] is False
    assert again["outcome"] == "already_finalized"
    # release 也救不回 finalized（不冒充恢复）
    assert env["svc"].release_approval_claims(
        [cid], agent_id="bot1") == []
    assert _states(env)[cid] == "finalized"
    assert env["svc"].store.get_request(
        request_id)["consumed_at"] == consumed_at
    env["svc"].complete_approval_claims([cid], agent_id="bot1")
    done = env["svc"].finalize_approval_claims_detailed(
        [cid], agent_id="bot1")
    assert done["ok"] is False
    assert done["outcome"] == "already_completed"
    kinds = [a["kind"] for a in env["svc"].list_audit(limit=50)]
    assert "approval_claim_finalize_rejected" in kinds
    assert SECRET not in json.dumps(
        env["svc"].list_audit(limit=50), ensure_ascii=False)


def test_finalize_expired_lease_fail_closed_then_reuse(env):
    request_id = _approve(env)
    claimed = vault.claim_entry_use(
        env["entry"], "bot1", space_id="space-a")
    _expire(env)  # 租约过期但尚未对账：finalize 不得放行执行
    result = env["svc"].finalize_approval_claims_detailed(
        [claimed["claim_id"]], agent_id="bot1")
    assert result["ok"] is False and result["outcome"] == "expired"
    assert _states(env)[claimed["claim_id"]] == "claimed"
    env["svc"].release_approval_claims(
        [claimed["claim_id"]], agent_id="bot1")
    assert env["svc"].store.get_request(request_id)["consumed_at"] is None
    again = vault.claim_entry_use(env["entry"], "bot1", space_id="space-a")
    assert again["approval_request_id"] == request_id
    assert env["svc"].finalize_approval_claims(
        [again["claim_id"]], agent_id="bot1") is True


def test_batch_finalize_all_or_nothing_and_duplicate_ids(env):
    _approve(env)
    _approve(env, entry=env["entry_b"])
    first = vault.claim_entry_use(env["entry"], "bot1", space_id="space-a")
    second = vault.claim_entry_use(
        env["entry_b"], "bot1", space_id="space-a")
    assert env["svc"].finalize_approval_claims(
        [first["claim_id"]], agent_id="bot1") is True
    mixed = env["svc"].finalize_approval_claims_detailed(
        [second["claim_id"], first["claim_id"]], agent_id="bot1")
    assert mixed["ok"] is False
    assert _states(env)[second["claim_id"]] == "claimed"  # 整批未动
    # 重复 id 去重后可 finalize（恰好一次）
    assert env["svc"].finalize_approval_claims(
        [second["claim_id"], second["claim_id"]],
        agent_id="bot1") is True
    missing = env["svc"].finalize_approval_claims_detailed(
        ["no-such-claim"], agent_id="bot1")
    assert missing["ok"] is False and missing["outcome"] == "missing"


def test_concurrent_finalize_two_instances_only_one_wins(env):
    _approve(env)
    claimed = vault.claim_entry_use(
        env["entry"], "bot1", space_id="space-a")
    db = str(env["tmp"] / "perm.db")
    stores = [PermissionCenterStore(db), PermissionCenterStore(db)]
    barrier = threading.Barrier(2)
    results = []

    def run(store):
        barrier.wait(timeout=5)
        results.append(store.finalize_claims([claimed["claim_id"]]))

    threads = [threading.Thread(target=run, args=(s,)) for s in stores]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
    assert sorted(results) == [False, True]
    assert _states(env)[claimed["claim_id"]] == "finalized"


def test_concurrent_claim_two_instances_only_one_wins(env):
    _approve(env)
    db = str(env["tmp"] / "perm.db")
    stores = [PermissionCenterStore(db), PermissionCenterStore(db)]
    barrier = threading.Barrier(2)
    results = []

    def run(store, claim_id):
        barrier.wait(timeout=5)
        results.append(store.claim_approved_request(
            "bot1", vault.USE_CATEGORY, vault.USE_ACTION,
            vault.USE_OPERATION, claim_id=claim_id, kind="vault",
            resource=vault._resource_of(env["entry"]),
            space_id="space-a"))

    threads = [threading.Thread(target=run, args=(s, f"claim-{i}"))
               for i, s in enumerate(stores)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
    assert sum(1 for r in results if r is not None) == 1
    assert len(env["svc"].store.list_claims()) == 1


def test_finalize_vault_execution_repeat_not_reexecuted(env):
    _approve(env)
    claimed = vault.claim_entry_use(
        env["entry"], "bot1", space_id="space-a")
    assert vault_runtime.finalize_vault_execution(
        [claimed["claim_id"]], agent_id="bot1",
        space_id="space-a") is None
    repeat = vault_runtime.finalize_vault_execution(
        [claimed["claim_id"]], agent_id="bot1", space_id="space-a")
    assert repeat["code"] == "approval_claim_already_finalized"
    assert repeat["claim_released"] is False
    assert SECRET not in json.dumps(repeat, ensure_ascii=False)
    assert _states(env)[claimed["claim_id"]] == "finalized"


def test_unapproved_cross_agent_entry_space_locked_fail_closed(env):
    # 未批
    with pytest.raises(PermissionError):
        vault.claim_entry_use(env["entry"], "bot1", space_id="space-a")
    assert env["svc"].store.list_claims() == []
    _approve(env)
    # 跨员工：bot2 偷 bot1 的批准
    with pytest.raises(PermissionError):
        vault.claim_entry_use(env["entry"], "bot2", space_id="space-a")
    # 跨条目：批准绑 entry a，claim entry b
    with pytest.raises(PermissionError):
        vault.claim_entry_use(env["entry_b"], "bot1", space_id="space-a")
    # 跨 Space
    with pytest.raises(PermissionError):
        vault.claim_entry_use(env["entry"], "bot1", space_id="space-b")
    assert env["svc"].store.list_claims() == []
    # 锁定
    env["store"].set("vault/lock", "1")
    with pytest.raises(PermissionError):
        vault.claim_entry_use(env["entry"], "bot1", space_id="space-a")
    env["store"].set("vault/lock", "0")
    assert env["svc"].store.list_claims() == []
    # 全部拒绝后批准未被烧，正路仍可 claim+finalize
    claimed = vault.claim_entry_use(
        env["entry"], "bot1", space_id="space-a")
    assert env["svc"].finalize_approval_claims(
        [claimed["claim_id"]], agent_id="bot1") is True
    assert SECRET not in json.dumps(env["audits"])
