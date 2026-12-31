"""主人复核接力③：takeover 后任务不得从原 Space 视图消失。

口径：tasks.space_id 是任务归属的公司/Space（claim 保留 task_space、
sync_view_task/sync_team_execution 均 COALESCE 保留），不是当前
执行者的绑定。主人接管只是负责人变人类；置 NULL 会让任务从原
Space 列表/任务墙消失（主人接管后在原上下文找不到），且 NULL 行
在 visible_space_ids 口径下对所有人可见（隔离被放宽成全局）。
修法：保留原 space_id，不走全局可见。
"""
import pytest

from src.company_space import CompanySpaceStore, _reset_company_space_store


@pytest.fixture
def company_env(tmp_path, monkeypatch):
    db = str(tmp_path / "company_space.db")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", db)
    _reset_company_space_store()
    store = CompanySpaceStore(db)
    a = store.create_company("公司A", "boss")
    b = store.create_company("公司B", "boss")
    store.bind_bot("bot-a", a["company_id"])
    store.bind_bot("bot-b", b["company_id"])
    yield {"a": a, "b": b, "store": store}
    _reset_company_space_store()


def _goal(gid, agent=None):
    entry = {"goal_id": gid, "natural_language": gid, "state": "pending",
             "owner_account_id": "boss", "tasks": []}
    if agent:
        entry["assigned_agent"] = agent
    return entry


def _ledger(tmp_path):
    from src.gateway.task_ledger import TaskLedger

    return TaskLedger(str(tmp_path / "ledger.db"))


def test_takeover_keeps_task_in_original_space(tmp_path, company_env):
    led = _ledger(tmp_path)
    space_a = company_env["a"]["space_id"]
    space_b = company_env["b"]["space_id"]
    led.sync_goal(_goal("g-a", "bot-a"))
    assert led.get_task("g-a")["space_id"] == space_a

    taken = led.takeover("g-a", principal="boss", reason="主人接管")
    assert taken["assignee"]["type"] == "human"
    assert taken["assignee"]["id"] == "boss"
    # 归属不随负责人变人类而消失：仍在原 Space 视图内
    assert taken["space_id"] == space_a
    assert [t["task_id"] for t in
            led.list_tasks(space_id=space_a)["items"]] == ["g-a"]
    assert led.list_tasks(space_id=space_b)["items"] == []
    # 隔离不放宽：只看得见 B 的人仍看不见 A 的接管任务
    assert led.list_tasks(visible_space_ids=[space_b])["items"] == []
    assert [t["task_id"] for t in led.list_tasks(
        visible_space_ids=[space_a])["items"]] == ["g-a"]
    led.close()


def test_goal_reprojection_after_takeover_keeps_space(tmp_path, company_env):
    led = _ledger(tmp_path)
    space_a = company_env["a"]["space_id"]
    led.sync_goal(_goal("g-a", "bot-a"))
    led.takeover("g-a", principal="boss")
    # goal 写穿透再投影（human_hold 下负责人仍是人类）不得清掉归属
    led.sync_goal(_goal("g-a", "bot-a"))
    task = led.get_task("g-a")
    assert task["space_id"] == space_a
    assert task["assignee"]["type"] == "human"
    led.close()


def test_assign_to_human_keeps_space_assign_to_bot_moves(
        tmp_path, company_env):
    led = _ledger(tmp_path)
    space_a = company_env["a"]["space_id"]
    space_b = company_env["b"]["space_id"]
    led.sync_goal(_goal("g-a", "bot-a"))
    # 批量派活默认 assignee_type=human：同 takeover，不 evict 出 Space
    led.set_assignee("g-a", assignee_type="human", assignee_id="boss",
                     assignee_name="boss")
    assert led.get_task("g-a")["space_id"] == space_a
    # 明确改派到 B 公司员工：归属跟随（既有口径不变）
    led.set_assignee("g-a", assignee_type="agent", assignee_id="bot-b",
                     assignee_name="")
    assert led.get_task("g-a")["space_id"] == space_b
    led.close()


def test_takeover_of_spaceless_task_stays_spaceless(tmp_path, company_env):
    led = _ledger(tmp_path)
    led.sync_goal(_goal("g-none"))
    assert led.get_task("g-none")["space_id"] is None
    taken = led.takeover("g-none", principal="boss")
    assert taken["space_id"] is None  # 不臆造归属
    led.close()
