"""任务统一残留 B 片守卫（2026-12-25）：legacy 读观察计数 +
task_drafts 确认幂等/失败可重试/WhatsApp 确认面。

破坏性项不在本文件：不删 legacy 面、不给 task_drafts 加 task_id
列、不改确认直建台账——只计数与修确认中转的真缺陷。
"""
from __future__ import annotations

import sqlite3
import threading
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from src.company_space.store import CompanySpaceStore
from src.gateway import connections as conn_mod
from src.gateway.task_unify_residual import residual_report
from src.integrations.task_drafts import TaskDraftStore
from src.observability.api_usage import ApiUsageStore
from src.spaces.adapter import ConvergedSpaces, LegacySpaceReadOnly
from src.spaces.store import SpaceStore


def _ctx(principal="boss"):
    return SimpleNamespace(principal=principal, subtree=(principal,),
                           is_root=True)


# ---------------------------------------------------------- legacy 计数

def test_legacy_read_counter_persists_and_snapshots(tmp_path):
    db = str(tmp_path / "api_usage.db")
    store = ApiUsageStore(db)
    assert store.record_legacy_space_read("get_legacy") is True
    assert store.record_legacy_space_read("get_legacy") is True
    assert store.record_legacy_space_read("list_legacy") is True
    assert store.record_legacy_space_read("bogus") is False
    snap = ApiUsageStore(db).snapshot()
    reads = snap["legacy_space_reads"]
    assert reads["total"] == 3
    assert reads["by_kind"] == {"get_legacy": 2, "list_legacy": 1}
    assert reads["started_at"] > 0
    assert reads["last_seen"] >= reads["started_at"]


def test_adapter_counts_only_legacy_serving(tmp_path):
    auth = CompanySpaceStore(str(tmp_path / "company.db"))
    legacy = SpaceStore(str(tmp_path / "spaces.db"))
    old = legacy.create_space("boss", "老空间")
    kinds = []
    ad = ConvergedSpaces(auth, legacy, legacy_read_observer=kinds.append)
    # 权威空间读不计数
    mine = ad.create_space("boss", "新空间")
    assert ad.get_space(mine["space_id"], ["boss"]) is not None
    assert kinds == []
    # legacy 列表/详情/写拒绝各计一次
    listed = ad.list_spaces(["boss"])
    assert any(s["source"] == "legacy" for s in listed)
    assert ad.get_space(old["space_id"], ["boss"])["source"] == "legacy"
    with pytest.raises(LegacySpaceReadOnly):
        ad.add_task(old["space_id"], "活", "boss")
    assert kinds == ["list_legacy", "get_legacy", "write_rejected_legacy"]
    # 回填映射后 legacy id 别名解析计数，列表不再含 legacy 视图
    auth.put_legacy_map(old["space_id"], mine["space_id"],
                        mine["company_id"])
    kinds.clear()
    view = ad.get_space(old["space_id"], ["boss"])
    assert view["legacy_space_id"] == old["space_id"]
    assert kinds == ["alias_resolved"]
    kinds.clear()
    ad.list_spaces(["boss"])
    assert kinds == []


def test_adapter_observer_failure_never_breaks_read(tmp_path):
    auth = CompanySpaceStore(str(tmp_path / "company.db"))
    legacy = SpaceStore(str(tmp_path / "spaces.db"))
    old = legacy.create_space("boss", "老空间")

    def boom(kind):
        raise RuntimeError("counter down")

    ad = ConvergedSpaces(auth, legacy, legacy_read_observer=boom)
    assert ad.get_space(old["space_id"], ["boss"])["source"] == "legacy"


def test_residual_report_reads_observation_counter(tmp_path):
    obs_db = str(tmp_path / "api_usage.db")
    ApiUsageStore(obs_db).record_legacy_space_read("get_legacy")
    ledger = tmp_path / "ledger.db"
    sqlite3.connect(str(ledger)).execute(
        "CREATE TABLE tasks(task_id TEXT, title TEXT, status TEXT,"
        " source TEXT, space_id TEXT, human_hold INTEGER)")
    report = residual_report(ledger_db=str(ledger),
                             observation_db=obs_db)
    legacy = report["legacy_space_tasks"]
    assert legacy["observation_counter_present"] is True
    assert legacy["read_observation"]["total"] == 1
    assert legacy["read_observation"]["by_kind"] == {"get_legacy": 1}
    assert not any("legacy" in g for g in report["structural_gaps"])
    # 未给观察库：如实报无证据，不伪造零调用
    bare = residual_report(ledger_db=str(ledger))
    assert bare["legacy_space_tasks"]["observation_counter_present"] is False
    assert any("legacy" in g for g in bare["structural_gaps"])


# ---------------------------------------------------------- 草稿确认

def _draft_env(tmp_path, monkeypatch, source="gmail"):
    store = TaskDraftStore(str(tmp_path / "drafts.db"))
    draft = store.create(source=source, title="办件事", account_id="boss")
    monkeypatch.setattr(conn_mod, "_draft_store", lambda: store)
    created = []

    class FakeTeam:
        def create_task(self, title, created_by):
            created.append((title, created_by))
            return {"task_id": f"team-{len(created)}"}

    monkeypatch.setattr("src.team.store.SquadTaskStore", FakeTeam)
    return store, draft, created


def test_confirm_twice_creates_one_task(tmp_path, monkeypatch):
    store, draft, created = _draft_env(tmp_path, monkeypatch)
    first = conn_mod.confirm_gmail_draft(draft["draft_id"], _ctx())
    second = conn_mod.confirm_gmail_draft(draft["draft_id"], _ctx())
    assert first["task_id"] == "team-1"
    assert second["task_id"] is None
    assert len(created) == 1
    assert store.get(draft["draft_id"])["status"] == "confirmed"


def test_confirm_concurrent_creates_one_task(tmp_path, monkeypatch):
    store, draft, created = _draft_env(tmp_path, monkeypatch)
    barrier = threading.Barrier(4)
    results = []

    def run():
        barrier.wait(timeout=10)
        results.append(
            conn_mod.confirm_gmail_draft(draft["draft_id"], _ctx()))

    threads = [threading.Thread(target=run) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
    assert len(created) == 1
    assert sum(1 for r in results if r["task_id"]) == 1


def test_confirm_create_failure_reverts_to_draft(tmp_path, monkeypatch):
    store, draft, created = _draft_env(tmp_path, monkeypatch)

    class BoomTeam:
        def create_task(self, title, created_by):
            raise RuntimeError("team db down")

    monkeypatch.setattr("src.team.store.SquadTaskStore", BoomTeam)
    with pytest.raises(RuntimeError):
        conn_mod.confirm_gmail_draft(draft["draft_id"], _ctx())
    # 不卡死在 confirmed：回 draft 可重试
    assert store.get(draft["draft_id"])["status"] == "draft"


def test_whatsapp_draft_confirm_and_source_guard(tmp_path, monkeypatch):
    store, draft, created = _draft_env(tmp_path, monkeypatch,
                                       source="whatsapp")
    # Gmail 面不得确认 WhatsApp 草稿（来源不符中性 404，零建任务）
    with pytest.raises(HTTPException) as exc:
        conn_mod.confirm_gmail_draft(draft["draft_id"], _ctx())
    assert exc.value.status_code == 404
    assert created == []
    assert store.get(draft["draft_id"])["status"] == "draft"
    out = conn_mod.confirm_whatsapp_draft(draft["draft_id"], _ctx())
    assert out["task_id"] == "team-1"
    assert created[0][0].startswith("[WhatsApp待办]")


def test_dismiss_after_confirm_keeps_confirmed(tmp_path, monkeypatch):
    store, draft, created = _draft_env(tmp_path, monkeypatch)
    conn_mod.confirm_gmail_draft(draft["draft_id"], _ctx())
    out = conn_mod.dismiss_gmail_draft(draft["draft_id"], _ctx())
    assert out["draft"]["status"] == "confirmed"
    assert len(created) == 1
