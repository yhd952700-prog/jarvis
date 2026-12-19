"""后端五家融合第五批 C：保留项删旧负测。

- organization/enoch 旧派活面已删（生产导入 0，facade 改指唯一权威）；
- collaboration 未用派活面（sync delegate/pipeline/research/discuss/
  broadcast）已删，delegate_async 先登记 delegation_registry 唯一面；
- team/dispatcher advance 先登记唯一面；
- 跨 Space / 环 / 深度 fail-closed：拒绝即不执行，不回退旧面。
"""

from __future__ import annotations

import importlib

import pytest

from src.ai.delegation_registry import REGISTRY, run_with_chain


class _EchoProvider:
    def __init__(self):
        self.prompts = []

    def generate_with_retry(self, prompt, **kwargs):
        self.prompts.append(prompt)
        return f"OUT({prompt})"


def _make_team():
    from src.ai.collaboration import MultiAgentTeam, Role

    provider = _EchoProvider()
    team = MultiAgentTeam(name="five5", provider=provider)
    manager = team.hire(Role.MANAGER)
    researcher = team.hire(Role.RESEARCHER)
    return team, provider, manager, researcher


def test_organization_and_enoch_modules_retired():
    for name in ("src.ai.organization", "src.ai.enoch"):
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module(name)


def test_collaboration_unused_dispatch_surfaces_retired():
    from src.ai.collaboration import MultiAgentTeam

    for method in ("delegate", "pipeline", "research", "discuss", "broadcast"):
        assert not hasattr(MultiAgentTeam, method), method


def test_collaboration_cross_space_dispatch_rejected_not_executed():
    from src.ai.collaboration import Role

    team, provider, manager, _researcher = _make_team()
    result = team.delegate_async(
        manager, Role.RESEARCHER, "查资料",
        space_id="space-a", child_space_id="space-b",
    )
    assert result["status"] == "failed"
    assert "跨 Space" in result["error"]
    assert provider.prompts == []


def test_collaboration_cycle_dispatch_rejected_not_executed():
    from src.ai.collaboration import Role

    team, provider, manager, researcher = _make_team()
    result = run_with_chain(
        (researcher,),
        lambda: team.delegate_async(manager, Role.RESEARCHER, "查资料"),
    )
    assert result["status"] == "failed"
    assert "环" in result["error"]
    assert provider.prompts == []


def test_collaboration_depth_dispatch_rejected_not_executed():
    from src.ai.collaboration import Role

    team, provider, manager, _researcher = _make_team()
    chain = tuple(f"bot-{i}" for i in range(9))
    result = run_with_chain(
        chain,
        lambda: team.delegate_async(manager, Role.RESEARCHER, "查资料"),
    )
    assert result["status"] == "failed"
    assert "深度" in result["error"]
    assert provider.prompts == []


def test_collaboration_dispatch_registers_delegation():
    from src.ai.collaboration import Role

    team, _provider, manager, researcher = _make_team()
    before = {r.delegation_id for r in REGISTRY.list_recent()}
    result = team.delegate_async(manager, Role.RESEARCHER, "查资料")
    assert result["status"] == "accepted"
    assert result.get("delegation_id")
    # 等后台线程收尾登记（finish 进 recent）。
    import time

    for _ in range(100):
        recent = {r.delegation_id: r for r in REGISTRY.list_recent()}
        if result["delegation_id"] in recent:
            break
        time.sleep(0.05)
    record = recent[result["delegation_id"]]
    assert record.parent_agent_id == manager
    assert record.child_agent_id == researcher
    assert record.status == "completed"
    assert result["delegation_id"] not in before


def test_dispatcher_cross_space_subtask_rejected_not_executed(tmp_path):
    from src.team.dispatcher import advance_task, create_team_task
    from src.team.store import TeamStore

    store = TeamStore(str(tmp_path / "team.db"))
    task = create_team_task(store, "整理文件", "principal-1")
    result = advance_task(
        store, task["task_id"], "principal-1",
        space_id="space-a", child_space_id="space-b",
    )
    subtask = result["subtasks"][0]
    assert subtask["status"] == "failed"
    assert "跨 Space" in str(subtask.get("detail") or "")


def test_dispatcher_cycle_subtask_rejected_not_executed(tmp_path):
    from src.team.dispatcher import advance_task, create_team_task
    from src.team.store import TeamStore

    store = TeamStore(str(tmp_path / "team.db"))
    task = create_team_task(store, "整理文件", "principal-1")
    result = run_with_chain(
        ("team:files",),
        lambda: advance_task(store, task["task_id"], "principal-1"),
    )
    subtask = result["subtasks"][0]
    assert subtask["status"] == "failed"
    assert "环" in str(subtask.get("detail") or "")


def test_dispatcher_advance_registers_delegation(tmp_path):
    from src.team.dispatcher import advance_task, create_team_task
    from src.team.store import TeamStore

    store = TeamStore(str(tmp_path / "team.db"))
    task = create_team_task(store, "整理文件", "principal-1")
    result = advance_task(store, task["task_id"], "principal-1")
    assert result["subtasks"][0]["status"] == "done"
    recent = [r for r in REGISTRY.list_recent() if r.task_id == task["task_id"]]
    assert len(recent) == 1
    assert recent[0].child_agent_id == "team:files"
    assert recent[0].status == "completed"
