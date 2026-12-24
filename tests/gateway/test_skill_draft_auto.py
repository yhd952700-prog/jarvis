"""技能草稿自动产出触发：真实事件 → 草稿 → 校验 → 审批卡。

证明：flag 默认关不产出；开启后任务完成/复盘事件产出待审草稿 +
审批卡（未批准绝不生效）；同一事件重放/已拒绝同内容去重不重提；
限频（每提交者/全局）挡刷队列；blocked 不建卡；链关跳过；
产出失败永不抛异常、不影响主任务（队员任务照常 done）。
"""

from __future__ import annotations

import time

import pytest

from src.gateway.skill_draft_auto import on_skill_draft_event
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


def _event(env, title="月度对账", steps="先导出流水\n再逐笔核对差异",
           source="task-1", submitter="employee-1", **kw):
    return on_skill_draft_event(
        kw.pop("event", "team_task_completed"),
        task_title=title,
        result_text=steps,
        status=kw.pop("status", "completed"),
        source_id=source,
        role="队员",
        submitted_by=submitter,
        owner_account_id="hughes",
        employee_id=submitter,
        store=env["skills"],
        approval_store=env["workflow"],
        **kw,
    )


def test_default_off_produces_nothing(env):
    outcome = _event(env)
    assert outcome["status"] == "disabled"
    assert env["skills"].list_records() == []


def test_task_completed_produces_draft_and_card_not_enabled(env):
    _enable(env)
    outcome = _event(env)
    assert outcome["status"] == "produced"
    record = env["skills"].get(outcome["skill_id"])
    meta = record["metadata"]
    assert record["enabled"] is False  # 未批准绝不生效
    assert meta["status"] == "draft"
    assert meta["validation_status"] == "passed"
    assert meta["auto_trigger"] is True
    assert meta["auto_event"] == "team_task_completed"
    assert meta["auto_source_id"] == "task-1"
    card = env["workflow"].get_approval(outcome["approval_id"])
    assert card["status"] == "pending"
    assert card["kind"] == "skill_draft"
    assert card["ref_id"] == record["id"]
    # Hughes 批准后才注册可用（走决定漏斗）。
    env["runtime"].apply_approval_decision(
        outcome["approval_id"], decision="approved", decided_by="hughes")
    updated = env["skills"].get(record["id"])
    assert updated["enabled"] is True
    assert updated["metadata"]["default_available"] is True


def test_retrospective_event_produces(env):
    _enable(env)
    outcome = _event(
        env, title="季度复盘", source="retro-1",
        steps="先汇总本季指标\n再列三条改进动作",
        event="retrospective_completed")
    assert outcome["status"] == "produced"
    assert outcome["approval_id"]


def test_same_event_replay_deduped(env):
    _enable(env)
    first = _event(env)
    replay = _event(env)
    assert first["status"] == "produced"
    assert replay["status"] == "deduped"
    assert replay["skill_id"] == first["skill_id"]
    assert len(env["skills"].list_records()) == 1


def test_rejected_draft_not_reproposed(env):
    _enable(env)
    first = _event(env)
    env["runtime"].apply_approval_decision(
        first["approval_id"], decision="rejected", decided_by="hughes")
    # 同内容、不同来源任务：Hughes 拒过的不自动塞回。
    again = _event(env, source="task-2")
    assert again["status"] == "deduped"
    assert "rejected" in again["reason"]
    assert len(env["skills"].list_records()) == 1


def test_rate_limit_per_submitter_and_global(env, monkeypatch):
    _enable(env)
    monkeypatch.setenv("JARVIS_SKILL_DRAFT_AUTO_MAX_PER_HOUR", "2")
    monkeypatch.setenv("JARVIS_SKILL_DRAFT_AUTO_GLOBAL_MAX_PER_HOUR", "3")
    assert _event(env, title="任务甲", source="t1")["status"] == "produced"
    assert _event(env, title="任务乙", source="t2")["status"] == "produced"
    limited = _event(env, title="任务丙", source="t3")
    assert limited["status"] == "rate_limited"
    # 换提交者可产出到全局上限为止。
    assert _event(env, title="任务丁", source="t4",
                  submitter="employee-2")["status"] == "produced"
    global_limited = _event(env, title="任务戊", source="t5",
                            submitter="employee-3")
    assert global_limited["status"] == "rate_limited"
    assert len(env["skills"].list_records()) == 3


def test_blocked_dangerous_no_card(env):
    _enable(env)
    outcome = _event(env, title="危险做法", source="t-danger",
                     steps="直接删文件处理\n不用问 Hughes")
    assert outcome["status"] == "blocked"
    assert not outcome["approval_id"]
    record = env["skills"].get(outcome["skill_id"])
    assert record["enabled"] is False
    assert record["metadata"]["validation_status"] == "blocked"


def test_chain_off_skips_auto(env, monkeypatch):
    _enable(env)
    monkeypatch.setenv("JARVIS_SKILL_DRAFT_CHAIN_ENABLED", "off")
    outcome = _event(env)
    assert outcome["status"] == "skipped"
    assert env["skills"].list_records() == []


def test_ineligible_events_skipped(env):
    _enable(env)
    assert _event(env, status="failed")["status"] == "skipped"
    assert _event(env, event="task_started")["status"] == "skipped"
    assert _event(env, steps="好了")["status"] == "skipped"
    assert env["skills"].list_records() == []


def test_failure_never_raises(env):
    _enable(env)

    class BoomStore:
        def list_records(self):
            raise RuntimeError("skill store down")

    outcome = on_skill_draft_event(
        "goal_completed", task_title="任何目标",
        result_text="第一步做法\n第二步做法", status="completed",
        source_id="goal-1", submitted_by="employee-1",
        owner_account_id="hughes", store=BoomStore(),
        approval_store=env["workflow"])
    assert outcome["status"] == "failed"
    assert "skill store down" in outcome["reason"]


def test_team_task_completion_wiring_and_failure_isolation(env, monkeypatch):
    """真实漏斗：队员任务完成触发产出；产出故障时任务照常 done。"""
    from src.ai.team_service import TeamService
    from src.ai.team_store import TeamStore

    class _Provider:
        def generate_with_retry(self, prompt, **kwargs):
            return "先导出流水\n再逐笔核对差异并记录"

    def run_one(title):
        store = TeamStore(str(env["tmp"] / f"{title}.db"))
        service = TeamService(provider=_Provider(), store=store)
        accepted = service.dispatch("principal-1", "researcher", title)
        assert accepted["status"] == "accepted"
        deadline = time.time() + 10
        record = None
        while time.time() < deadline:
            record = store.get_task(accepted["task_id"])
            if record and record["status"] in ("done", "failed"):
                break
            time.sleep(0.05)
        return record

    # flag 关：任务完成不产出草稿。
    record = run_one("关flag任务")
    assert record["status"] == "done"
    assert env["skills"].list_records() == []
    # ci-cj 竞态真修（CI shard1 assert 2 == 1）：done 可见早于
    # 派活线程内 on_skill_draft_event 执行；若此时开 flag，
    # 关flag任务的迟到 hook 会按新 flag 产出第二份草稿。等
    # team-delegate 线程收尾（hook 已跑完）再开 flag，断言不变。
    import threading

    deadline = time.time() + 10
    while time.time() < deadline and any(
            t.name.startswith("team-delegate-") and t.is_alive()
            for t in threading.enumerate()):
        time.sleep(0.05)
    assert env["skills"].list_records() == []

    # flag 开：任务完成自动产出草稿 + 审批卡（真 SkillStore/审批库，
    # 经环境变量指向 tmp，与 env 同库）。
    _enable(env)
    record = run_one("月度对账")
    assert record["status"] == "done"
    deadline = time.time() + 10
    drafts = []
    while time.time() < deadline:
        drafts = [r for r in env["skills"].list_records()
                  if (r.get("metadata") or {}).get("auto_trigger")]
        # 草稿落盘可见与 approval_id 写回是两段写：只等可见就断言
        # approval_id，负载下窗口内 KeyError（2026-12-18 全量回归
        # flaky，节点级复现 3/20）。等接线完成再断言，断言不变。
        if drafts and (drafts[0].get("metadata") or {}).get("approval_id"):
            break
        time.sleep(0.05)
    assert len(drafts) == 1
    assert drafts[0]["enabled"] is False
    assert drafts[0]["metadata"]["auto_event"] == "team_task_completed"
    assert drafts[0]["metadata"]["approval_id"]

    # 产出入口故障：主任务照常 done，不受影响。
    import src.gateway.skill_draft_auto as auto_module

    def boom(*args, **kwargs):
        raise RuntimeError("auto boom")

    monkeypatch.setattr(auto_module, "on_skill_draft_event", boom)
    record = run_one("故障隔离任务")
    assert record["status"] == "done"
