"""后端融合第七批 B：collaboration/dispatcher 迁 TeamOrchestrator 负测。

- ai.collaboration / team.dispatcher 整模块退役，生产引用 0；
- 角色表/allowlist 迁 team_service（唯一持有面）；
- 预绑定图不改派：预绑定执行者不在成员池即无人可派，不静默换人；
- 单任务派活不换人、不汇总（synthesize=False 不调 lead runner）；
- 待批挂起不执行、批准后经编排执行、跨 Space 批准拒绝留待批；
- 小队路由 advance 多子任务串行登记，research 进审批不假装完成。
"""

from __future__ import annotations

import importlib
import time

import pytest


class _EchoProvider:
    def __init__(self):
        self.prompts = []

    def generate_with_retry(self, prompt, **kwargs):
        self.prompts.append(prompt)
        return f"OUT({prompt})"


def _service(tmp_path, provider=None):
    from src.ai.team_service import TeamService
    from src.ai.team_store import TeamStore

    store = TeamStore(str(tmp_path / "team.db"))
    return TeamService(provider=provider or _EchoProvider(), store=store), store


def _wait_done(store, task_id, timeout=10):
    deadline = time.time() + timeout
    record = None
    while time.time() < deadline:
        record = store.get_task(task_id)
        if record["status"] in ("done", "failed", "needs_model"):
            return record
        time.sleep(0.05)
    return record


def test_retired_modules_not_importable():
    for name in ("src.ai.collaboration", "src.team.dispatcher"):
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module(name)


def test_role_tables_live_in_team_service():
    from src.ai.team_service import (
        DANGER_KINDS,
        ROLE_SYSTEM_PROMPTS,
        ROLE_TOOL_ALLOWLIST,
        Role,
    )

    assert Role.RESEARCHER.value == "researcher"
    assert Role.RESEARCHER in ROLE_SYSTEM_PROMPTS
    assert "python_compute" in ROLE_TOOL_ALLOWLIST["researcher"]
    assert ROLE_TOOL_ALLOWLIST["manager"] is None
    assert "delete_file" in DANGER_KINDS


def test_preassigned_member_not_in_pool_never_reassigned():
    from src.ai.orchestration import TeamOrchestrator, build_preassigned_graph

    calls = []

    def runner(bot_id, brief, *, idempotency_key):
        calls.append(bot_id)
        return "ok"

    graph = build_preassigned_graph(
        "goal_x", "目标",
        [{"id": "t1", "description": "活", "bot_id": "ghost"}],
    )
    orch = TeamOrchestrator(
        graph, [{"id": "bot-a", "name": "甲", "job": "调研"}],
        runner, allow_substitute=False, synthesize=False)
    result = orch.run("goal_x", task_timeout_seconds=30, max_parallel=1)
    assert result["status"] == "failed"
    assert calls == []  # 不静默改派 bot-a，也不调汇总


def test_single_dispatch_no_synthesis_lead_call(tmp_path):
    provider = _EchoProvider()
    service, store = _service(tmp_path, provider)
    result = service.dispatch("principal-1", "researcher", "查竞品")
    assert result["status"] == "accepted"
    record = _wait_done(store, result["task_id"])
    assert record["status"] == "done"
    # 只有队员一次执行，没有 lead 汇总轮。
    assert len(provider.prompts) == 1
    assert "查竞品" in provider.prompts[0]


def test_held_dispatch_not_executed_until_approved(tmp_path):
    provider = _EchoProvider()
    service, store = _service(tmp_path, provider)
    held = service.dispatch(
        "principal-1", "coder", "删掉旧文件",
        approval_required=True, danger_kind="delete_file")
    assert held["status"] == "awaiting_approval"
    assert provider.prompts == []
    approved = service.approve_task(held["task_id"], "principal-1")
    assert approved["status"] == "accepted"
    record = _wait_done(store, held["task_id"])
    assert record["status"] == "done"
    assert len(provider.prompts) == 1


def test_held_cross_space_approval_rejected_stays_held(tmp_path):
    provider = _EchoProvider()
    service, store = _service(tmp_path, provider)
    held = service.dispatch(
        "principal-1", "coder", "删掉旧文件",
        approval_required=True, danger_kind="delete_file",
        space_id="space-a", child_space_id="space-b")
    assert held["status"] == "awaiting_approval"
    approved = service.approve_task(held["task_id"], "principal-1")
    assert approved["status"] == "failed"
    assert "跨 Space" in approved["error"]
    assert store.get_task(held["task_id"])["status"] == "awaiting_approval"
    assert provider.prompts == []


def test_busy_member_scales_out_until_cap_then_rejected(tmp_path):
    """V4 动态扩编：同角色全忙增派同角色队员（上限内并行），达上限才拒。"""
    from src.ai.team_service import MAX_MEMBERS_PER_ROLE

    class _SlowProvider:
        def generate_with_retry(self, prompt, **kwargs):
            time.sleep(1.0)
            return "done"

    service, store = _service(tmp_path, _SlowProvider())
    accepted = []
    for i in range(MAX_MEMBERS_PER_ROLE):
        result = service.dispatch("principal-1", "researcher", f"慢活{i}")
        assert result["status"] == "accepted", result
        accepted.append(result)
    # 扩编队员是不同 agent、同一角色。
    assert len({r["agent_id"] for r in accepted}) == MAX_MEMBERS_PER_ROLE
    assert all(r["role"] == "researcher" for r in accepted)
    formation = service.team_formation()["roles"]["researcher"]
    assert formation["members"] == MAX_MEMBERS_PER_ROLE
    assert formation["cap"] == MAX_MEMBERS_PER_ROLE
    # 达上限仍全忙：拒绝、不抢占。
    over = service.dispatch("principal-1", "researcher", "超额")
    assert over["status"] == "failed"
    assert "no available" in over["error"]
    for r in accepted:
        assert _wait_done(store, r["task_id"])["status"] == "done"
    # 干完后复用扩编队员，不再增派。
    again = service.dispatch("principal-1", "researcher", "再来一件")
    assert again["status"] == "accepted"
    assert service.team_formation()["roles"]["researcher"]["members"] == MAX_MEMBERS_PER_ROLE
    assert _wait_done(store, again["task_id"])["status"] == "done"


def test_team_route_multi_subtask_advance(tmp_path):
    from src.gateway.team import advance_task, create_team_task
    from src.team.store import SquadTaskStore

    store = SquadTaskStore(str(tmp_path / "route.db"))
    task = create_team_task(store, "整理文件并查资料", "principal-1")
    result = advance_task(store, task["task_id"], "principal-1")
    by_kind = {s["kind"]: s for s in result["subtasks"]}
    assert by_kind["files"]["status"] == "done"
    # research 无真实 handler：进审批，不假装完成。
    assert by_kind["research"]["status"] == "needs_decision"
    assert result["status"] == "waiting_decision"


def test_scaled_member_cross_space_still_rejected(tmp_path):
    """扩编队员同守 Space：跨 Space 派活登记拒绝且不执行、队员释放。"""
    provider = _EchoProvider()
    service, store = _service(tmp_path, provider)
    result = service.dispatch(
        "principal-1", "coder", "跨界活",
        space_id="space-a", child_space_id="space-b")
    assert result["status"] == "failed"
    assert "跨 Space" in result["error"]
    assert provider.prompts == []
    # 拒绝后队员已释放，可正常接活。
    ok = service.dispatch("principal-1", "coder", "正常活", space_id="space-a")
    assert ok["status"] == "accepted"
    assert _wait_done(store, ok["task_id"])["status"] == "done"
