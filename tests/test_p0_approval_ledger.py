"""P0 线3 统一审批账本 + 保留边界（F1-F5）。

覆盖：落盘失败 fail-closed、host_command 落盘/过期/审计/一次性
消费/重启恢复、probation 回滚、workflow expired 真落盘、保留
边界 allow-always 创建与命中双排除、绕过五类（未批不执行、绑
参数改参拒、重复消费拒、撤销后旧会话拒、自批敏感拒）。
"""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.workflow.engine as engine_module
import src.workflow.scheduler as scheduler_module
import src.workflow.store as store_module
from src.ai.approval import ApprovalPersistError, ApprovalWorkflow
from src.ai.host_command.approval import ApprovalInterface, HostApprovalPersistError
from src.ai.host_command.models import HostCommandRequest
from src.ai.probation import ProbationGate, new_probation_record
from src.common.reserved_boundary import (
    approval_reserved_operation,
    is_reserved_operation,
    reserved_operation_in,
)
from src.gateway.ai_management import GoalViewer
from src.gateway.approvals_center import approval_fingerprint, build_router
from src.workflow.engine import WorkflowRuntime
from src.workflow.store import StoreError, WorkflowStore


class _AuditStub:
    def __init__(self):
        self.events = []

    def log_event(self, **kwargs):
        self.events.append(kwargs)


def _host_req(**over):
    base = {
        "command": "rm report.txt",
        "actor": "bot-1",
        "adapter": "filesystem",
        "use_shell": False,
        "cwd": "/home/alice/workspace",
        "capabilities_required": ["fs.delete"],
    }
    base.update(over)
    return HostCommandRequest(**base)


# ── F1 ai gate fail-closed ───────────────────────────────────


def test_f1_submit_persist_failure_not_created(tmp_path):
    blocker = tmp_path / "blocker"
    blocker.write_text("x")
    wf = ApprovalWorkflow(audit_store=_AuditStub(), persist_path=blocker / "db.sqlite")
    with pytest.raises(ApprovalPersistError) as exc:
        wf.submit(subject="s", action="a", requester="bot")
    assert exc.value.status_code == 503
    assert wf.pending() == []


def test_f1_decide_persist_failure_rolls_back_and_retry_works(tmp_path, monkeypatch):
    path = tmp_path / "ledger.db"
    wf = ApprovalWorkflow(audit_store=_AuditStub(), persist_path=path)
    req = wf.submit(subject="s", action="a", requester="bot")

    def boom(_req):
        raise OSError("disk full")

    monkeypatch.setattr(wf, "_persist_update", boom)
    with pytest.raises(ApprovalPersistError):
        wf.approve(req.id, "hughes")
    assert wf.status(req.id) == "pending"  # 内存不推进
    monkeypatch.undo()
    # 重启视角：账面仍 pending
    wf2 = ApprovalWorkflow(audit_store=_AuditStub(), persist_path=path)
    assert wf2.status(req.id) == "pending"
    decided = wf.approve(req.id, "hughes")
    assert decided is not None and decided.status.value == "approved"
    wf3 = ApprovalWorkflow(audit_store=_AuditStub(), persist_path=path)
    assert wf3.status(req.id) == "approved"


def test_f1_double_decide_refused(tmp_path):
    wf = ApprovalWorkflow(audit_store=_AuditStub(), persist_path=tmp_path / "l.db")
    req = wf.submit(subject="s", action="a", requester="bot")
    assert wf.approve(req.id, "hughes") is not None
    assert wf.approve(req.id, "hughes") is None
    assert wf.reject(req.id, "hughes") is None


# ── F2 host_command 落盘 ─────────────────────────────────────


def test_f2_restart_recovers_pending_and_unconsumed_grant(tmp_path):
    path = tmp_path / "ledger.db"
    events = []
    ai = ApprovalInterface(persist_path=path, audit_hook=events.append)
    pending = ai.request(_host_req(command="rm a.txt"), "r1")
    granted = ai.request(_host_req(), "r2")
    assert ai.grant(granted.approval_id, by="hughes") is True

    # 重启：新实例同账本
    ai2 = ApprovalInterface(persist_path=path, audit_hook=events.append)
    assert ai2.pending()[pending.approval_id].status == "pending"
    assert ai2.is_granted(granted.approval_id) is True
    assert ai2.granted_id_for(_host_req()) == granted.approval_id
    # 一次性消费：跨实例重复消费拒
    assert ai2.consume(granted.approval_id) is True
    assert ai.consume(granted.approval_id) is False
    ai3 = ApprovalInterface(persist_path=path, audit_hook=events.append)
    assert ai3.consume(granted.approval_id) is False
    assert ai3.granted_id_for(_host_req()) is None
    kinds = [e["event"] for e in events]
    assert "requested" in kinds and "granted" in kinds and "consumed" in kinds


def test_f2_unapproved_and_changed_params_refused(tmp_path):
    ai = ApprovalInterface(persist_path=tmp_path / "l.db", audit_hook=lambda e: None)
    ar = ai.request(_host_req(), "r")
    assert ai.granted_id_for(_host_req()) is None  # 未批不执行
    assert ai.consume(ar.approval_id) is False
    assert ai.grant(ar.approval_id, by="hughes") is True
    # 绑参数：改 cwd / 加能力 / 改命令一律拒
    assert ai.granted_id_for(_host_req(cwd="/etc")) is None
    assert ai.granted_id_for(
        _host_req(capabilities_required=["fs.delete", "net.admin"])
    ) is None
    assert ai.granted_id_for(_host_req(command="rm -rf /")) is None
    assert ai.granted_id_for(_host_req()) == ar.approval_id


def test_f2_revoke_effective_for_old_session(tmp_path):
    path = tmp_path / "l.db"
    old = ApprovalInterface(persist_path=path, audit_hook=lambda e: None)
    ar = old.request(_host_req(), "r")
    assert old.grant(ar.approval_id, by="hughes") is True
    other = ApprovalInterface(persist_path=path, audit_hook=lambda e: None)
    assert other.revoke(ar.approval_id, by="hughes") is True
    # 旧会话重读账本：撤销后拒
    assert old.is_granted(ar.approval_id) is False
    assert old.granted_id_for(_host_req()) is None
    assert old.consume(ar.approval_id) is False


def test_f2_self_approval_refused(tmp_path):
    ai = ApprovalInterface(persist_path=tmp_path / "l.db", audit_hook=lambda e: None)
    ar = ai.request(_host_req(actor="bot-1"), "r")
    assert ai.grant(ar.approval_id, by="bot-1") is False
    assert ai.is_granted(ar.approval_id) is False
    assert ai.grant(ar.approval_id, by="") is False
    assert ai.grant(ar.approval_id, by="hughes") is True


def test_f2_expiry_pending_and_grant(tmp_path):
    clock = {"now": 1000.0}
    ai = ApprovalInterface(
        persist_path=tmp_path / "l.db", ttl_seconds=60,
        audit_hook=lambda e: None, now_fn=lambda: clock["now"],
    )
    pending = ai.request(_host_req(command="rm a"), "r")
    granted = ai.request(_host_req(), "r")
    assert ai.grant(granted.approval_id, by="hughes") is True
    clock["now"] = 2000.0
    assert ai.grant(pending.approval_id, by="hughes") is False
    assert ai.is_granted(granted.approval_id) is False
    assert ai.consume(granted.approval_id) is False
    assert ai.granted_id_for(_host_req()) is None


def test_f2_audit_failure_blocks_grant(tmp_path):
    def bad_hook(_event):
        raise RuntimeError("audit down")

    ai = ApprovalInterface(persist_path=tmp_path / "l.db", audit_hook=lambda e: None)
    ar = ai.request(_host_req(), "r")
    ai._audit_hook = bad_hook
    with pytest.raises(HostApprovalPersistError):
        ai.grant(ar.approval_id, by="hughes")
    ai._audit_hook = lambda e: None
    assert ai.is_granted(ar.approval_id) is False


def test_kill_restart_recovery_subprocess(tmp_path):
    """子进程建单+批准后硬退出（模拟 kill），父进程同账本恢复。"""
    db = tmp_path / "ledger.db"
    code = (
        "import os\n"
        "from src.ai.host_command.approval import ApprovalInterface\n"
        "from src.ai.host_command.models import HostCommandRequest\n"
        f"ai = ApprovalInterface(persist_path={str(db)!r}, audit_hook=lambda e: None)\n"
        "ar = ai.request(HostCommandRequest(command='rm report.txt', actor='bot-1',"
        " adapter='filesystem', cwd='/home/alice/workspace',"
        " capabilities_required=['fs.delete']), 'r')\n"
        "assert ai.grant(ar.approval_id, by='hughes')\n"
        "print(ar.approval_id, flush=True)\n"
        "os._exit(0)  # 硬退出：无清理、无 atexit\n"
    )
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]))
    out = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True,
        env=env, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    approval_id = out.stdout.strip().splitlines()[-1]
    ai = ApprovalInterface(persist_path=db, audit_hook=lambda e: None)
    assert ai.is_granted(approval_id) is True
    assert ai.consume(approval_id) is True
    assert ai.consume(approval_id) is False


# ── F3 probation 回滚 ────────────────────────────────────────


def test_f3_probation_persist_failure_rolls_back(tmp_path):
    wf = ApprovalWorkflow(audit_store=_AuditStub(), persist_path=tmp_path / "l.db")
    gate = ProbationGate(workflow=wf)
    record = new_probation_record()
    record["approved_streak"] = 4  # 下一件达标升级
    verdict = gate.authorize(record, "bot-1", {"kind": "task_execute"})
    approval_id = verdict["approval_id"]

    def bad_persist(_rec):
        raise OSError("employee store down")

    with pytest.raises(OSError):
        gate.decide(record, approval_id, "hughes", True, persist=bad_persist)
    # 计数/放权/pending/workflow 全回滚
    assert record["approved_streak"] == 4
    assert record["total_approved"] == 0
    assert record["state"] == "probation"
    assert record["pending"][approval_id]["status"] == "pending"
    assert wf.status(approval_id) == "pending"
    # 重试成功只计一次并升级
    saved = []
    result = gate.decide(record, approval_id, "hughes", True, persist=saved.append)
    assert result["ok"] is True
    assert result["promoted_to"] == "supervised"
    assert record["total_approved"] == 1
    assert len(saved) == 1


# ── F4 workflow expired 真落盘 ───────────────────────────────


def test_f4_workflow_expired_is_persisted(tmp_path):
    store = WorkflowStore(db_path=str(tmp_path / "wf.db"))
    approval = store.create_approval(
        run_id="", step_id="", node_id="", def_id="adhoc",
        title="t", operation="op", reason="", approvers=["root"],
        submitted_by="root", owner_account_id="root",
        timeout_seconds=10, kind="workflow", action_text="op", targets=[],
    )
    # Negative timeouts are refused fail-closed (ttl_value); backdate
    # the stored expiry to simulate an elapsed approval.
    conn = sqlite3.connect(str(tmp_path / "wf.db"))
    conn.execute(
        "UPDATE workflow_approvals SET expires_at=? WHERE approval_id=?",
        (1.0, approval["approval_id"]))
    conn.commit()
    conn.close()
    with pytest.raises(StoreError) as exc:
        store.decide_approval(
            approval["approval_id"], decision="approved", decided_by="root"
        )
    assert exc.value.code == "approval_expired"
    # expired 真落盘，不被事务回滚
    assert store.get_approval(approval["approval_id"])["status"] == "expired"
    with pytest.raises(StoreError):
        store.decide_approval(
            approval["approval_id"], decision="approved", decided_by="root"
        )


# ── F5/P0-2 保留边界 ─────────────────────────────────────────


def test_f5_reserved_boundary_unit():
    for op in ("payment", "purchase", "contract", "spending", "credential"):
        assert is_reserved_operation(op)
    assert is_reserved_operation("pay")
    assert is_reserved_operation("api_key")
    assert not is_reserved_operation("send_email")
    assert reserved_operation_in("make_payment") == "payment"
    assert reserved_operation_in("credential-read") == "credential"
    assert reserved_operation_in("付款给供应商") == "payment"
    assert reserved_operation_in("write file") is None
    assert approval_reserved_operation(
        {"operation": "general", "action_text": "buy credits", "targets": []}
    ) == "purchase"


@pytest.fixture()
def center_env(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "wf.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    runtime = WorkflowRuntime(store=store_module.get_workflow_store(), bridge=None)
    engine_module._runtime = runtime
    rules_file = tmp_path / "rules.json"
    app = FastAPI()
    root = GoalViewer(principal="root", subtree=("root",), is_root=True)
    app.include_router(build_router(lambda: root, rules_file=str(rules_file)))
    yield {
        "store": store_module.get_workflow_store(),
        "client": TestClient(app),
        "rules_file": rules_file,
        "tmp": tmp_path,
    }
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()


def _make_approval(store, operation, action_text=None):
    return store.create_approval(
        run_id="", step_id="", node_id="", def_id="adhoc",
        title=operation, operation=operation, reason="",
        approvers=["root"], submitted_by="root", owner_account_id="root",
        timeout_seconds=1800, kind="workflow",
        action_text=action_text or operation, targets=[],
    )


@pytest.mark.parametrize(
    "operation", ["payment", "purchase", "contract", "spending", "credential"]
)
def test_f5_allow_always_reserved_forbidden(center_env, operation):
    store, client = center_env["store"], center_env["client"]
    approval = _make_approval(store, operation)
    res = client.post(
        f"/v1/approvals-center/{approval['approval_id']}/allow-always", json={}
    )
    assert res.status_code == 403, res.text
    # 决定未落、规则未建；逐件 allow-once 仍可（Hughes 本人批）
    assert store.get_approval(approval["approval_id"])["status"] == "pending"
    assert client.get("/v1/approvals-center/rules").json()["count"] == 0
    ok = client.post(
        f"/v1/approvals-center/{approval['approval_id']}/allow-once", json={}
    )
    assert ok.status_code == 200, ok.text


def test_f5_preseeded_reserved_rule_never_matches(center_env):
    store, client = center_env["store"], center_env["client"]
    approval = _make_approval(store, "payment")
    record = store.get_approval(approval["approval_id"])
    rule = {
        "rule_id": "rule_evil",
        "kind": record.get("kind") or "",
        "fingerprint": approval_fingerprint(record),
        "operation": "payment",
        "action_text": "payment",
        "targets": [],
        "title": "payment",
        "created_by": "root",
        "created_at": 0,
        "source_approval_id": approval["approval_id"],
    }
    center_env["rules_file"].write_text(
        json.dumps({"version": 1, "rules": [rule]}), encoding="utf-8"
    )
    applied = client.post("/v1/approvals-center/apply-rules", json={})
    assert applied.status_code == 200, applied.text
    assert applied.json()["approved_ids"] == []
    assert store.get_approval(approval["approval_id"])["status"] == "pending"
    listing = client.get("/v1/approvals-center").json()
    items = [i for g in listing["groups"] for i in g["approvals"]]
    assert items and items[0]["matched_rule"] is None


def test_f5_rule_persist_failure_no_decision(center_env, monkeypatch):
    store, client = center_env["store"], center_env["client"]
    approval = _make_approval(store, "write_file")
    import src.gateway.approvals_center as center_module

    def boom(_path, _rules):
        raise OSError("disk full")

    monkeypatch.setattr(center_module, "_save_rules", boom)
    res = client.post(
        f"/v1/approvals-center/{approval['approval_id']}/allow-always", json={}
    )
    assert res.status_code == 503, res.text
    assert store.get_approval(approval["approval_id"])["status"] == "pending"
