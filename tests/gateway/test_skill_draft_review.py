"""技能草稿复盘漏斗：真实复盘/失败信号 → 草稿 → 校验 → 审批卡。

证明：flag 默认关不产出；失败目标复盘如实标 failed（不冒充成功）
且来源可追溯（目标/员工/时间/子任务）；部分完成降 partial；
cancelled/无证据不触发；同目标重放与旧 goal_completed 草稿去重；
限频与链 flag 不绕过；批准前绝不生效、批准走决定漏斗；
队员任务真实失败漏斗产出失败复盘草稿且不影响任务终态。
"""

from __future__ import annotations

import time

import pytest

from src.gateway.skill_draft_auto import on_skill_draft_event
from src.gateway.skill_draft_review import (
    build_goal_retrospective,
    on_goal_retrospective,
    on_team_task_failure_retrospective,
)
from src.gateway.skill_store import SkillStore
from src.workflow import engine as engine_module
from src.workflow import store as store_module
from src.workflow.engine import WorkflowRuntime
from src.workflow.store import WorkflowStore


@pytest.fixture()
def env(tmp_path, monkeypatch):
    workspace = tmp_path / "ws"
    workspace.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(workspace))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.delenv("JARVIS_SKILL_DRAFT_CHAIN_ENABLED", raising=False)
    monkeypatch.delenv("JARVIS_SKILL_DRAFT_AUTO_ENABLED", raising=False)
    monkeypatch.delenv("JARVIS_SKILL_DRAFT_AUTO_MAX_PER_HOUR", raising=False)
    monkeypatch.delenv(
        "JARVIS_SKILL_DRAFT_AUTO_GLOBAL_MAX_PER_HOUR", raising=False)
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    workflow_store = WorkflowStore(str(tmp_path / "workflow.db"))
    runtime = WorkflowRuntime(store=workflow_store, bridge=None)
    engine_module._runtime = runtime
    yield {
        "skills": SkillStore(),
        "workflow": workflow_store,
        "runtime": runtime,
        "tmp": tmp_path,
        "monkeypatch": monkeypatch,
    }
    engine_module.reset_workflow_runtime()
    store_module.reset_workflow_stores()


def _enable(env):
    env["monkeypatch"].setenv("JARVIS_SKILL_DRAFT_AUTO_ENABLED", "on")


def _failed_goal(goal_id="goal-f1"):
    return {
        "goal_id": goal_id,
        "state": "failed",
        "natural_language": "月度对账",
        "assigned_agent": "employee-1",
        "completed_at": 1765900000.0,
        "evaluation": {
            "outcome": "failed",
            "summary": "对账未完成：流水导出后差异未核清",
            "replan_required": True,
        },
        "tasks": [
            {"id": "t1", "name": "导出流水", "status": "completed",
             "result": "先导出全月流水再按日汇总",
             "verification": "verified", "score": 0.9},
            {"id": "t2", "name": "核对差异", "status": "failed",
             "error": "差异金额对不上，缺少原始凭证"},
        ],
    }


def _feed(env, entry, **kw):
    return on_goal_retrospective(
        entry, submitted_by="employee-1", owner_account_id="hughes",
        employee_id="employee-1", store=env["skills"],
        approval_store=env["workflow"], **kw)


def test_default_off_produces_nothing(env):
    outcome = _feed(env, _failed_goal())
    assert outcome["status"] == "disabled"
    assert env["skills"].list_records() == []


def test_failed_goal_review_honest_and_traceable(env):
    _enable(env)
    outcome = _feed(env, _failed_goal())
    assert outcome["status"] == "produced"
    record = env["skills"].get(outcome["skill_id"])
    meta = record["metadata"]
    assert record["enabled"] is False  # 未批准绝不生效
    assert meta["auto_event"] == "retrospective_completed"
    assert meta["review_source_kind"] == "goal"
    assert meta["review_source_id"] == "goal-f1"
    assert meta["review_outcome"] == "failed"  # 失败不冒充成功
    assert meta["review_employee_id"] == "employee-1"
    assert meta["review_occurred_at"].startswith("2025-")
    assert meta["review_task_ids"] == ["t1", "t2"]
    assert meta["review_completed_task_count"] == 1
    assert meta["review_failed_task_count"] == 1
    assert meta["validation_status"] == "passed"
    assert "失败复盘" in record["name"]
    assert "失败教训" in record["content"]
    assert "成功做法" in record["content"]  # 完成的子任务如实保留
    card = env["workflow"].get_approval(outcome["approval_id"])
    assert card["status"] == "pending"
    assert card["kind"] == "skill_draft"
    # 审批链不绕过：Hughes 批准后才注册可用。
    env["runtime"].apply_approval_decision(
        outcome["approval_id"], decision="approved", decided_by="hughes")
    updated = env["skills"].get(record["id"])
    assert updated["enabled"] is True
    assert updated["metadata"]["default_available"] is True


def test_partial_never_upgraded_to_success(env):
    _enable(env)
    entry = _failed_goal("goal-p1")
    entry["state"] = "completed"
    entry["evaluation"] = {"outcome": "partial", "summary": "大部分完成"}
    review = build_goal_retrospective(entry)
    assert review["outcome"] == "partial"
    outcome = _feed(env, entry)
    assert outcome["status"] == "produced"
    meta = env["skills"].get(outcome["skill_id"])["metadata"]
    assert meta["review_outcome"] == "partial"


def test_succeeded_goal_review(env):
    _enable(env)
    entry = _failed_goal("goal-s1")
    entry["state"] = "completed"
    entry["evaluation"] = {"outcome": "success", "summary": "全部完成"}
    entry["tasks"] = [entry["tasks"][0]]
    outcome = _feed(env, entry)
    assert outcome["status"] == "produced"
    meta = env["skills"].get(outcome["skill_id"])["metadata"]
    assert meta["review_outcome"] == "succeeded"


def test_cancelled_and_evidenceless_goals_skipped(env):
    _enable(env)
    entry = _failed_goal("goal-c1")
    entry["state"] = "cancelled"
    assert build_goal_retrospective(entry) is None
    assert _feed(env, entry)["status"] == "skipped"
    thin = {"goal_id": "goal-t1", "state": "failed",
            "natural_language": "无证据目标", "tasks": [],
            "evaluation": None}
    assert _feed(env, thin)["status"] == "skipped"
    assert env["skills"].list_records() == []


def test_replay_and_legacy_goal_draft_deduped(env):
    _enable(env)
    first = _feed(env, _failed_goal())
    replay = _feed(env, _failed_goal())
    assert first["status"] == "produced"
    assert replay["status"] == "deduped"
    assert len(env["skills"].list_records()) == 1

    # 旧版 goal_completed 已为同一目标产出草稿时，复盘不再出第二份。
    legacy = on_skill_draft_event(
        "goal_completed", task_title="季度汇总",
        result_text="先汇总指标\n再列改进动作", status="completed",
        source_id="goal-legacy", submitted_by="employee-1",
        owner_account_id="hughes", employee_id="employee-1",
        store=env["skills"], approval_store=env["workflow"])
    assert legacy["status"] == "produced"
    entry = _failed_goal("goal-legacy")
    entry["natural_language"] = "季度汇总复盘"
    again = _feed(env, entry)
    assert again["status"] == "deduped"
    assert len(env["skills"].list_records()) == 2


def test_rate_limit_and_chain_flag_apply_to_review(env, monkeypatch):
    _enable(env)
    monkeypatch.setenv("JARVIS_SKILL_DRAFT_AUTO_MAX_PER_HOUR", "1")
    first = _failed_goal("goal-r1")
    assert _feed(env, first)["status"] == "produced"
    second = _failed_goal("goal-r2")
    second["natural_language"] = "库存盘点"
    # 不同证据才走限频；同证据（含改写）先合并去重、不占额度
    # （见 test_skill_draft_rewrite_link）。
    second["evaluation"]["summary"] = "盘点未完成：仓库存量与账面不一致"
    second["tasks"][0]["result"] = "先导出仓库存量再按品类汇总"
    second["tasks"][1]["error"] = "存量数字对不上，缺少出库记录"
    limited = _feed(env, second)
    assert limited["status"] == "rate_limited"

    monkeypatch.setenv("JARVIS_SKILL_DRAFT_CHAIN_ENABLED", "off")
    assert _feed(env, _failed_goal("goal-r3"))["status"] == "skipped"
    assert len(env["skills"].list_records()) == 1


def test_review_outcome_status_guard(env):
    """复盘事件只认如实结局；cancelled 等状态不进漏斗。"""
    _enable(env)
    outcome = on_skill_draft_event(
        "retrospective_completed", task_title="取消的复盘",
        result_text="第一条记录\n第二条记录", status="cancelled",
        source_id="goal-x", submitted_by="employee-1",
        owner_account_id="hughes", store=env["skills"],
        approval_store=env["workflow"])
    assert outcome["status"] == "skipped"
    # 非复盘事件仍不接受 failed 状态（完成口径不变）。
    outcome = on_skill_draft_event(
        "team_task_completed", task_title="失败任务",
        result_text="第一条记录\n第二条记录", status="failed",
        source_id="task-x", submitted_by="employee-1",
        owner_account_id="hughes", store=env["skills"],
        approval_store=env["workflow"])
    assert outcome["status"] == "skipped"
    assert env["skills"].list_records() == []


def test_team_task_failure_review_unit(env):
    _enable(env)
    outcome = on_team_task_failure_retrospective(
        task_title="整理客户名单", error_text="名单字段缺失，无法去重",
        task_id="task-f1", employee_id="employee-2", role="researcher",
        owner_account_id="hughes", store=env["skills"],
        approval_store=env["workflow"])
    assert outcome["status"] == "produced"
    record = env["skills"].get(outcome["skill_id"])
    meta = record["metadata"]
    assert meta["review_source_kind"] == "team_task"
    assert meta["review_source_id"] == "task-f1"
    assert meta["review_outcome"] == "failed"
    assert meta["review_employee_id"] == "employee-2"
    assert record["enabled"] is False
    assert "失败复盘" in record["name"]


def test_team_task_failure_real_funnel(env):
    """真实漏斗：队员执行失败落终态后产出失败复盘草稿。"""
    from src.ai.team_service import TeamService
    from src.ai.team_store import TeamStore

    class _FailingProvider:
        def generate_with_retry(self, prompt, **kwargs):
            raise ValueError("客户名单字段缺失，无法继续整理")

    def run_one(title):
        store = TeamStore(str(env["tmp"] / f"{title}.db"))
        service = TeamService(provider=_FailingProvider(), store=store)
        accepted = service.dispatch("principal-1", "researcher", title)
        assert accepted["status"] == "accepted"
        deadline = time.time() + 30
        record = None
        while time.time() < deadline:
            record = store.get_task(accepted["task_id"])
            if record and record["status"] in ("done", "failed"):
                break
            time.sleep(0.05)
        return accepted["task_id"], record

    # flag 关：任务失败不产出草稿，终态如实 failed。
    _, record = run_one("关flag失败任务")
    assert record["status"] == "failed"
    assert env["skills"].list_records() == []

    # flag 开：失败复盘草稿进待审队列（未生效）+ 审批卡。
    _enable(env)
    task_id, record = run_one("整理客户名单")
    assert record["status"] == "failed"
    deadline = time.time() + 30
    drafts = []
    while time.time() < deadline:
        drafts = [r for r in env["skills"].list_records()
                  if (r.get("metadata") or {}).get("review_source_kind")
                  == "team_task"]
        # 草稿落盘可见与 approval_id 写回是两段写：等接线完成再断言
        # （与 test_skill_draft_auto 同口径，断言不变）。
        if drafts and (drafts[0].get("metadata") or {}).get("approval_id"):
            break
        time.sleep(0.05)
    assert len(drafts) == 1
    meta = drafts[0]["metadata"]
    assert meta["review_source_id"] == task_id
    assert meta["review_outcome"] == "failed"
    assert drafts[0]["enabled"] is False
    assert meta["approval_id"]
