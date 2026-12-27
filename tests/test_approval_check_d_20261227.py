"""approval-check-d 2026-12-27: decision-approval建单 + host审批残留面。

探针实证（修复前）：
- approvers="alice" 逐字拆成 a/l/i/c/e，审批人名单全错；
- extra_inputs 覆盖 title/operation，审批人看到的与 run inputs 不一致；
- pending()/request() 返回共享对象，外部改 status="granted" 后
  consume() 读 True（内存假授权）；篡改 summary 容器 secret 进审计；
- legacy 迁移一行坏 created_at 拖垮整个账本启动，容器 actor/command
  str() repr 落 title/submitted_by；
- persist_path="" 静默降级内存（无持久无审计）；
- decision_status 容器 id 直达 sqlite 绑定崩。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
"""
import json
import os
import sqlite3

import pytest

import src.gateway.decision_approval as da
import src.workflow.store as ws
from src.ai.host_command.approval import ApprovalInterface
from src.ai.host_command.models import HostCommandRequest

S = {"api_key": "SECRET"}


def _req(**kw):
    base = dict(command="ls", adapter="local", actor="bot:a", cwd="/tmp",
                capabilities_required=["fs.read"])
    base.update(kw)
    return HostCommandRequest(**base)


class _FakeStore:
    def __init__(self):
        self.calls = []

    def create_run(self, *a, **k):
        self.calls.append(("run", k))
        return {"run_id": "r1"}

    def begin_step(self, *a, **k):
        self.calls.append(("step", k))
        return {"step_id": "s1"}

    def create_approval(self, *a, **k):
        self.calls.append(("appr", k))
        return {"approval_id": "a1"}


def _decision(monkeypatch, **kw):
    fake = _FakeStore()
    monkeypatch.setattr(ws, "get_workflow_store", lambda: fake)
    base = dict(title="t", operation="op", reason="r",
                submitted_by="alice", owner_account_id="alice")
    base.update(kw)
    return fake, da.create_decision_approval(**base)


def test_approvers_bare_string_is_one(monkeypatch):
    fake, _ = _decision(monkeypatch, approvers="alice")
    appr = dict(fake.calls)["appr"]
    assert appr["approvers"] == ["alice"]


def test_decision_garbage_refused_before_any_store_call(monkeypatch):
    for kw in (dict(approvers=[S]), dict(extra_inputs={"title": "EVIL"}),
               dict(extra_inputs={"operation": "shell.dangerous"}),
               dict(extra_inputs="x"), dict(extra_inputs={"api_key": "SECRET"}),
               dict(timeout_seconds=float("inf")), dict(amount=float("nan")),
               dict(space_id=S), dict(def_id=S), dict(title=S),
               dict(submitted_by="role:admin")):
        fake = _FakeStore()
        monkeypatch.setattr(ws, "get_workflow_store", lambda: fake)
        base = dict(title="t", operation="op", reason="r",
                    submitted_by="alice", owner_account_id="alice")
        base.update(kw)
        with pytest.raises((ValueError, TypeError)):
            da.create_decision_approval(**base)
        assert fake.calls == [], kw


def test_decision_status_garbage_id_reads_none(monkeypatch):
    class Fake:
        def get_approval(self, i):
            raise AssertionError("garbage id must not reach store")
    monkeypatch.setattr(ws, "get_workflow_store", lambda: Fake())
    assert da.decision_status(S) is None
    assert da.decision_status("") is None


def test_pending_and_request_return_copies():
    ai = ApprovalInterface()
    ar = ai.request(_req(), "r")
    ar.status = "granted"
    ai.pending()[ar.approval_id].status = "granted"
    ai.pending()[ar.approval_id].request_summary["command"] = "rm -rf"
    assert ai.consume(ar.approval_id) is False
    assert ai.pending()[ar.approval_id].status == "pending"
    assert ai.pending()[ar.approval_id].request_summary["command"] == "ls"


def test_audit_payload_never_rides_tampered_summary():
    events = []
    ai = ApprovalInterface(audit_hook=events.append)
    ar = ai.request(_req(), "r")
    # 篡改内部行（存量坏行形状）：审计面仍须判定清洗
    ai._pending[ar.approval_id].request_summary = {
        "actor": S, "command": S, "cwd": S, "capabilities_required": S,
        "api_key": "SECRET"}
    ai.grant(ar.approval_id, by="human:alice")
    assert "SECRET" not in json.dumps(events, default=str)


def test_persist_empty_path_refused():
    with pytest.raises(ValueError):
        ApprovalInterface(persist_path="")
    with pytest.raises(ValueError):
        ApprovalInterface(persist_path="   ")


def test_legacy_bad_row_does_not_brick_ledger(tmp_path):
    from src.workflow.store import WorkflowStore
    p = str(tmp_path / "w.db")
    WorkflowStore(p)
    c = sqlite3.connect(p)
    c.execute("CREATE TABLE host_command_approvals (approval_id TEXT,"
              " reason TEXT, summary_json TEXT, status TEXT,"
              " created_at TEXT, expires_at TEXT, decided_by TEXT,"
              " decided_at TEXT, consumed_at TEXT)")
    c.execute("INSERT INTO host_command_approvals VALUES (?,?,?,?,?,?,?,?,?)",
              ("approval-legacy1", "r",
               json.dumps({"actor": S, "command": S, "api_key": "SECRET"}),
               "granted", "not-a-date", None, None, None, None))
    c.execute("INSERT INTO host_command_approvals VALUES (?,?,?,?,?,?,?,?,?)",
              (S and "approval-legacy2", "r2", "{}", "pending",
               1700000000, None, None, None, None))
    c.commit()
    c.close()
    ai = ApprovalInterface(persist_path=p)  # 不崩
    rows = ai.pending()
    assert "SECRET" not in json.dumps(
        {k: v.request_summary for k, v in rows.items()}, default=str)
    # 坏 summary 的 granted 行永不匹配真命令
    assert ai.granted_id_for(_req()) is None
    assert os.path.exists(p)
