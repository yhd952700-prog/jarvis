"""V3-V10 收口分片 B: 审查自动派活 + escalate 汇审批 + 进化发布门。

负测: 自审拒绝 / 跨 Space 不派 / 环与超深 fail-closed / 无审查者停
reviewing 不造假 / escalate 跨 Space 中性 404 / 未批准 deploy 不应用。
"""
from __future__ import annotations

import pytest

from src.ai.delegation_registry import DelegationRegistry
from src.ai.evolution import EvolutionEngine
from src.gateway.review_orchestration import (
    apply_escalation_decision,
    assign_reviewer,
    escalate_to_approval,
    select_reviewer,
)
from src.gateway.task_ledger import LedgerError, TaskLedger
from src.workflow.store import WorkflowStore


def _ledger(tmp_path, *, author="bot-a", space="space-a",
            status="reviewing", human_hold=0):
    ledger = TaskLedger(str(tmp_path / "tasks.db"))
    with ledger._tx() as conn:
        conn.execute(
            "INSERT INTO tasks(task_id, goal_id, title, status,"
            " assignee_type, assignee_id, assignee_name,"
            " owner_account_id, space_id, human_hold,"
            " updated_at, last_seen_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            ("task-1", "goal-1", "交付物", status, "employee", author,
             author, "root", space, human_hold, 1.0, 1.0))
    return ledger


class _SpaceStore:
    def __init__(self, bots):
        self._bots = bots

    def bots_in_space(self, space_id):
        return [b for b in self._bots if b.get("_in") == space_id]


def _bot(bot_id, space="space-a"):
    return {"bot_id": bot_id, "space_id": space, "_in": space}


def test_assign_reviewer_excludes_author_and_dispatches(tmp_path):
    ledger = _ledger(tmp_path)
    registry = DelegationRegistry()
    result = assign_reviewer(
        "task-1", ledger=ledger, registry=registry,
        space_store=_SpaceStore([_bot("bot-a"), _bot("bot-b")]))
    assert result["assigned"] is True
    assert result["reviewer_id"] == "bot-b"  # 作者 bot-a 自审被剔
    steps = ledger.list_steps("task-1")
    assert steps[0]["assignee"]["id"] == "bot-b"
    assert ledger.get_task("task-1")["status"] == "reviewing"
    detail = ledger.task_detail("task-1")
    assert detail["review_assignment"]["reviewer_id"] == "bot-b"
    # 幂等: 同 attempt 不重复派
    again = assign_reviewer(
        "task-1", ledger=ledger, registry=registry,
        space_store=_SpaceStore([_bot("bot-a"), _bot("bot-b")]))
    assert again.get("idempotent") is True
    assert len(ledger.list_steps("task-1")) == 1


def test_assign_no_reviewer_stays_reviewing_no_fake_pass(tmp_path):
    ledger = _ledger(tmp_path)
    result = assign_reviewer(
        "task-1", ledger=ledger, registry=DelegationRegistry(),
        space_store=_SpaceStore([_bot("bot-a")]))  # 只有作者
    assert result == {"assigned": False, "reason": "no_reviewer_available",
                      "task_id": "task-1", "author_id": "bot-a"}
    task = ledger.get_task("task-1")
    assert task["status"] == "reviewing" and not task["human_hold"]
    assert ledger.list_steps("task-1") == []


def test_assign_cross_space_candidate_never_dispatched(tmp_path):
    ledger = _ledger(tmp_path)
    # 绑定表混入异 Space 行: 剔除, 不跨 Space 派活
    rogue = {"bot_id": "bot-x", "space_id": "space-b", "_in": "space-a"}
    result = assign_reviewer(
        "task-1", ledger=ledger, registry=DelegationRegistry(),
        space_store=_SpaceStore([_bot("bot-a"), rogue]))
    assert result["assigned"] is False
    assert ledger.list_steps("task-1") == []


def test_assign_cycle_and_depth_fail_closed(tmp_path):
    ledger = _ledger(tmp_path)
    store = _SpaceStore([_bot("bot-a"), _bot("bot-b")])
    # 链内成员不选 -> 无可用
    result = assign_reviewer(
        "task-1", ledger=ledger, registry=DelegationRegistry(),
        space_store=store, chain=("bot-b",))
    assert result["assigned"] is False
    # 超深: 链长达帽, 登记拒绝 fail-closed 停 reviewing
    deep = tuple(f"bot-{i}" for i in range(8))
    result = assign_reviewer(
        "task-1", ledger=ledger, registry=DelegationRegistry(),
        space_store=store, chain=deep)
    assert result["assigned"] is False
    assert result["reason"] == "delegation_rejected"
    assert ledger.get_task("task-1")["status"] == "reviewing"
    assert ledger.list_steps("task-1") == []


def test_select_reviewer_self_review_refused():
    assert select_reviewer([_bot("bot-a")], author_id="bot-a") is None


def test_escalate_approval_card_and_decision_advances(tmp_path):
    ledger = _ledger(tmp_path, human_hold=1)
    store = WorkflowStore(str(tmp_path / "wf.db"))
    card = escalate_to_approval(
        "task-1", ledger=ledger, approval_store=store,
        owner_account_id="root", submitted_by="bot-b",
        detail={"reviewers": ["bot-b", "bot-c"]})
    assert card["kind"] == "review_escalation"
    assert card["space_id"] == "space-a" and card["status"] == "pending"
    # 幂等建卡
    again = escalate_to_approval(
        "task-1", ledger=ledger, approval_store=store,
        owner_account_id="root")
    assert again["approval_id"] == card["approval_id"]
    # 跨 Space 裁决中性 404, 状态不变
    with pytest.raises(LedgerError) as exc:
        apply_escalation_decision(
            "task-1", decision="approved", space_id="space-b",
            ledger=ledger)
    assert exc.value.status_code == 404
    assert ledger.get_task("task-1")["status"] == "reviewing"
    # Hughes 拒绝 = 打回 running, attempt+1, 清 human_hold
    out = apply_escalation_decision(
        "task-1", decision="rejected", decided_by="root",
        approval_id=card["approval_id"], space_id="space-a",
        ledger=ledger)
    assert out["status"] == "running"
    task = ledger.get_task("task-1")
    assert task["attempt_count"] == 1 and not task["human_hold"]


def test_escalate_approve_completes(tmp_path):
    ledger = _ledger(tmp_path, human_hold=1)
    out = apply_escalation_decision(
        "task-1", decision="approved", decided_by="root",
        space_id="space-a", ledger=ledger)
    assert out["status"] == "completed"


def test_evolution_high_deploy_gate_unapproved_never_applies(tmp_path):
    cards = []

    def creator(exp):
        cards.append(exp.id)
        return {"approval_id": "ap_gate1"}

    eng = EvolutionEngine(store_path=str(tmp_path / "evo.json"),
                          deploy_gate_creator=creator)
    exp_id = eng.propose("改核心", 1.0, "patch", category="core_code",
                         proposer="bot-a")
    eng.benchmark(exp_id, 2.0)
    assert eng.approve(exp_id, "root", owner_approved=True) is True
    # 未演练先拦（沙盒演练门与发布门双过才应用）
    assert eng.deploy(exp_id) is False and len(cards) == 0
    eng.rehearse(exp_id, [__import__("sys").executable, "-c", "pass"], ".")
    # deploy 只生成发布门待办, 未批准不应用
    assert eng.deploy(exp_id) is False
    assert eng.get(exp_id).status.value == "APPROVED"
    assert eng.get(exp_id).deploy_gate_status == "pending"
    # 重复 deploy 不重复建单
    assert eng.deploy(exp_id) is False and len(cards) == 1
    # 错 approval_id 裁决不应用
    out = eng.apply_deploy_gate_decision(
        exp_id, decision="approved", approval_id="ap_wrong")
    assert out["applied"] is False
    # owner 拒绝不应用
    out = eng.apply_deploy_gate_decision(
        exp_id, decision="rejected", decided_by="root",
        approval_id="ap_gate1")
    assert out["applied"] is False
    assert eng.get(exp_id).status.value == "APPROVED"
    # 重新请求 + 批准才真应用, 账本落痕可回滚
    assert eng.deploy(exp_id) is False and len(cards) == 2
    out = eng.apply_deploy_gate_decision(
        exp_id, decision="approved", decided_by="root",
        approval_id="ap_gate1")
    assert out["applied"] is True
    assert eng.get(exp_id).status.value == "APPLIED"
    events = [h["event"] for h in eng.history(exp_id)]
    assert "deploy_gate_requested" in events and "deployed" in events
    assert eng.rollback(exp_id) is True
    # 持久化读回 gate 痕
    eng2 = EvolutionEngine(store_path=str(tmp_path / "evo.json"))
    assert eng2.get(exp_id).deploy_gate_approval_id == "ap_gate1"


def test_evolution_low_deploy_stays_auto(tmp_path):
    eng = EvolutionEngine(store_path=str(tmp_path / "evo.json"))
    exp_id = eng.propose("偏好", 1.0, "pref", category="preference")
    eng.benchmark(exp_id, 2.0)
    assert eng.approve(exp_id, "auto") is True
    assert eng.deploy(exp_id) is True
    assert eng.get(exp_id).deploy_gate_status == ""


def test_decision_funnel_escalate_and_evolution_gate(tmp_path, monkeypatch):
    """既有审批决定漏斗真推进: escalate 批准完成任务; 进化门批准应用。"""
    import src.gateway.evolution_api as evo_api
    import src.workflow.engine as engine_module
    import src.workflow.store as store_module
    from src.gateway.task_ledger import (
        get_task_ledger, reset_task_ledger_instances)
    from src.workflow.engine import WorkflowRuntime

    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "wf.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_TASK_LEDGER_DB", str(tmp_path / "tasks.db"))
    monkeypatch.setenv("JARVIS_EVOLUTION_STORE", str(tmp_path / "evo.json"))
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    reset_task_ledger_instances()
    evo_api._engine = None
    try:
        store = store_module.get_workflow_store()
        runtime = WorkflowRuntime(store=store, bridge=None)
        ledger = get_task_ledger()
        with ledger._tx() as conn:
            conn.execute(
                "INSERT INTO tasks(task_id, goal_id, title, status,"
                " assignee_type, assignee_id, owner_account_id, space_id,"
                " human_hold, updated_at, last_seen_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                ("task-9", "goal-9", "交付物", "reviewing", "employee",
                 "bot-a", "root", "space-a", 1, 1.0, 1.0))
        card = escalate_to_approval(
            "task-9", ledger=ledger, approval_store=store,
            owner_account_id="root")
        result = runtime.apply_approval_decision(
            card["approval_id"], decision="approved", decided_by="root")
        assert result["review_escalation"]["status"] == "completed"
        assert ledger.get_task("task-9")["status"] == "completed"

        eng = evo_api.get_engine()
        exp_id = eng.propose("改核心", 1.0, "patch",
                             category="core_code", proposer="bot-a")
        eng.benchmark(exp_id, 2.0)
        assert eng.approve(exp_id, "root", owner_approved=True) is True
        eng.rehearse(exp_id, [__import__("sys").executable, "-c", "pass"], ".")
        assert eng.deploy(exp_id) is False  # 只建发布门待办
        gate_id = eng.get(exp_id).deploy_gate_approval_id
        assert gate_id and store.get_approval(gate_id)["kind"] == (
            "evolution_deploy")
        assert eng.get(exp_id).status.value == "APPROVED"
        result = runtime.apply_approval_decision(
            gate_id, decision="approved", decided_by="root")
        assert result["evolution_deploy"]["applied"] is True
        assert eng.get(exp_id).status.value == "APPLIED"
    finally:
        evo_api._engine = None
        reset_task_ledger_instances()
        engine_module.reset_workflow_runtime()
        store_module.reset_workflow_stores()
