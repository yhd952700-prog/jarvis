"""身份再收敛回归：employee 索引 / org / team / budget / a3m /
memory 标签 / 四 backfill 启动迁移。

口径：不可变 Agent ID 为关联键，旧名兼容保留、不删数据；
回填有变更才备份、幂等、可回滚、重名不猜。
"""

from __future__ import annotations

import json
import os
import sqlite3

import pytest


def _write_json(path, payload):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False)


# ── employee JSON 二级索引 ────────────────────────────────────


def test_employee_id_index_and_id_addressing(tmp_path):
    from src.ai.employee_store import EmployeeStore

    path = str(tmp_path / "jarvis_employees.json")
    _write_json(path, {"version": 1, "employees": {
        "老人": {"name": "老人", "employee_id": "", "agents": [], "tasks": []},
        "新人": {"name": "新人", "employee_id": "emp-new", "agents": [], "tasks": []},
    }})
    store = EmployeeStore(path)
    result = store.backfill_employee_ids()
    assert result["filled"] == ["老人"]
    assert result["index_updated"] is True
    document = json.loads(open(path, encoding="utf-8").read())
    old_id = document["employees"]["老人"]["employee_id"]
    assert document["employee_id_index"] == {old_id: "老人", "emp-new": "新人"}
    assert store.list_employee_ids() == sorted([old_id, "emp-new"])
    assert store.load_by_ref(old_id).name == "老人"
    assert store.load_by_ref("新人").employee_id == "emp-new"
    # 幂等：第二次零填充、零备份
    again = store.backfill_employee_ids()
    assert again["filled"] == [] and again["backup_path"] is None
    # 按 id 改名：id 不变、索引目标更新、旧名键迁移
    renamed = store.rename_by_id(old_id, "老前辈")
    assert renamed.employee_id == old_id
    document = json.loads(open(path, encoding="utf-8").read())
    assert document["employee_id_index"][old_id] == "老前辈"
    assert "老人" not in document["employees"]
    assert store.load_by_id(old_id).name == "老前辈"
    # 按 id 删除；名字不冒认 id
    assert store.remove_by_id("新人") is False
    assert store.remove_by_id("emp-new") is True
    assert store.load_by_id("emp-new") is None


def test_employee_duplicate_id_not_indexed_not_guessed(tmp_path):
    from src.ai.employee_store import EmployeeStore

    path = str(tmp_path / "jarvis_employees.json")
    _write_json(path, {"version": 1, "employees": {
        "甲": {"name": "甲", "employee_id": "dup", "agents": [], "tasks": []},
        "乙": {"name": "乙", "employee_id": "dup", "agents": [], "tasks": []},
    }})
    store = EmployeeStore(path)
    store.backfill_employee_ids()
    document = json.loads(open(path, encoding="utf-8").read())
    assert "dup" not in document["employee_id_index"]
    assert store.load_by_id("dup") is None


# ── org subject_agent_id 入口 ─────────────────────────────────


def test_org_subject_agent_id_input_and_mismatch(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_ORG_DB", str(tmp_path / "org.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    from src.ai.employee_store import EmployeeStore

    analyst = EmployeeStore().create_employee("analyst", role_description="数据")
    import src.gateway.org as org

    # 只给 agent_id（subject_id 空）可写
    kind, subject_id, _label, agent_id = org._clean_subject(
        "employee", "", analyst.employee_id
    )
    assert (kind, subject_id, agent_id) == (
        "employee", "analyst", analyst.employee_id,
    )
    # 名与 id 不是同一人：422 不写
    with pytest.raises(Exception) as excinfo:
        org._clean_subject("employee", "analyst", "emp-other")
    assert getattr(excinfo.value, "status_code", None) == 422


# ── team members agent_id ─────────────────────────────────────


def test_team_member_agent_id_backfill_rollback(tmp_path):
    from src.team.store import SquadTaskStore

    store = SquadTaskStore(str(tmp_path / "team.db"))
    member = store.create_member("alice", "researcher", "分析师")
    assert member["agent_id"] == ""
    dup = store.create_member("alice", "writer", "同名")
    store.create_member("bob", "writer", "分析师")  # 跨 owner 同名
    bots = [
        {"id": "bot-a", "name": "分析师", "owner": "alice"},
        {"id": "bot-b", "name": "分析师", "owner": "bob"},
        {"id": "bot-1", "name": "同名", "owner": "alice"},
        {"id": "bot-2", "name": "同名", "owner": "alice"},
    ]
    result = store.backfill_agent_ids(bots=bots)
    assert result["updated"] == 2  # alice/bob 各自按 owner 解析
    assert result["skipped_ambiguous"] == 1
    assert result["backup_path"] and os.path.exists(result["backup_path"])
    assert store.get_member_by_agent_id("alice", "bot-a")["member_id"] == member["member_id"]
    assert store.get_member_by_agent_id("bob", "bot-a") is None
    assert store.get_member(dup["member_id"])["agent_id"] == ""
    # 幂等零备份 + 回滚
    again = store.backfill_agent_ids(bots=bots)
    assert again["updated"] == 0 and again["backup_path"] is None
    store.rollback_agent_id_backfill(result["backup_path"])
    assert store.get_member(member["member_id"])["agent_id"] == ""
    # 新写入带 agent_id，改名不变
    created = store.create_member("alice", "coder", "工程师", agent_id="bot-c")
    renamed = store.update_member(created["member_id"], "alice", name="高级工程师")
    assert renamed["agent_id"] == "bot-c"


def test_team_member_legacy_db_column_migration(tmp_path):
    path = str(tmp_path / "team.db")
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE team_members (member_id TEXT PRIMARY KEY, owner TEXT,"
        " kind TEXT, name TEXT, model_id TEXT, active INTEGER,"
        " created_at REAL, updated_at REAL)"
    )
    conn.execute(
        "INSERT INTO team_members VALUES ('m1','alice','k','旧人',NULL,1,1,1)"
    )
    conn.commit()
    conn.close()
    from src.team.store import SquadTaskStore

    store = SquadTaskStore(path)
    assert store.get_member("m1")["agent_id"] == ""


# ── budget agent_id 键 ────────────────────────────────────────


def test_budget_backfill_migrates_key_and_legacy_name_reads(tmp_path, monkeypatch):
    path = str(tmp_path / "budgets.json")
    _write_json(path, {"version": 1, "employees": {
        "分析师": {"policy": {"enabled": True, "calls_limit": 5, "period": "day"},
                   "window": "", "usage": {"calls": 2}},
        "同名": {"policy": {"enabled": True, "calls_limit": 5, "period": "day"},
                 "window": "", "usage": {"calls": 1}},
        "bot-x": {"policy": {"enabled": True, "calls_limit": 9, "period": "day"},
                  "window": "", "usage": {"calls": 0},
                  "agent_id": "bot-x", "employee_name": "已迁"},
    }})
    import src.ai.budget as budget

    bots = [
        {"id": "bot-a", "name": "分析师"},
        {"id": "bot-1", "name": "同名"},
        {"id": "bot-2", "name": "同名"},
    ]
    result = budget.backfill_budget_agent_ids(bots=bots, path=path)
    assert result["updated"] == 1
    assert result["skipped_ambiguous"] == 1
    assert result["backup_path"] and os.path.exists(result["backup_path"])
    document = json.loads(open(path, encoding="utf-8").read())
    assert "分析师" not in document["employees"]
    assert document["employees"]["bot-a"]["employee_name"] == "分析师"
    assert document["employees"]["bot-a"]["usage"]["calls"] == 2
    assert "同名" in document["employees"]  # 重名不猜、数据保留
    again = budget.backfill_budget_agent_ids(bots=bots, path=path)
    assert again["updated"] == 0 and again["backup_path"] is None
    # 旧名仍可读迁键后的条目（monkeypatch 默认路径到隔离文件）
    monkeypatch.setattr(budget, "default_path", lambda: path)
    view = budget.get_employee_budget("分析师")
    assert view["configured"] is True and view["agent_id"] == "bot-a"
    view_by_id = budget.get_employee_budget("分析师", agent_id="bot-a")
    assert view_by_id["usage"]["calls"] == view["usage"]["calls"]
    # 回滚恢复名键
    budget.rollback_budget_agent_backfill(result["backup_path"], path=path)
    document = json.loads(open(path, encoding="utf-8").read())
    assert "分析师" in document["employees"]


def test_budget_write_with_agent_id_converges_key(tmp_path, monkeypatch):
    path = str(tmp_path / "budgets.json")
    import src.ai.budget as budget

    monkeypatch.setattr(budget, "default_path", lambda: path)
    budget.set_employee_budget("分析师", {"calls_limit": 3})
    document = json.loads(open(path, encoding="utf-8").read())
    assert "分析师" in document["employees"]
    budget.set_employee_budget("分析师", {"calls_limit": 4}, agent_id="bot-a")
    document = json.loads(open(path, encoding="utf-8").read())
    assert list(document["employees"]) == ["bot-a"]
    assert document["employees"]["bot-a"]["employee_name"] == "分析师"
    # 按旧名结算仍落到同一条（不双记）
    budget.record_goal_usage("分析师", {"calls": 1})
    document = json.loads(open(path, encoding="utf-8").read())
    assert list(document["employees"]) == ["bot-a"]
    assert document["employees"]["bot-a"]["usage"]["calls"] == 1
    assert document["employees"]["bot-a"]["agent_id"] == "bot-a"


# ── memory 标签回填 ───────────────────────────────────────────


def test_memory_tag_backfill_and_legacy_read(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "memory.db"))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    import src.gateway.account_memory as memory

    memory.record_entry_for_owner(
        "alice", "旧记忆", source="employee",
        tags=["employee", "employee:分析师", "goal:g1"],
    )
    memory.record_entry_for_owner(
        "alice", "新记忆", source="employee",
        tags=["employee", "employee:emp-9"],
    )
    employees = [{"name": "分析师", "employee_id": "emp-9"}]
    # 回填前：按 id 只见新记忆，按旧名双认见两条
    assert len(memory.list_employee_entries("alice", "emp-9")) == 1
    assert len(memory.list_employee_entries("alice", "emp-9", legacy_name="分析师")) == 2
    result = memory.backfill_employee_tags(employees=employees)
    assert result["updated"] == 1
    assert result["backup_path"] and os.path.exists(result["backup_path"])
    entries = memory.list_employee_entries("alice", "emp-9")
    assert len(entries) == 2
    old = [e for e in entries if e["text"] == "旧记忆"][0]
    assert "employee:分析师" in old["tags"]  # 旧标签保留不删
    assert "employee:emp-9" in old["tags"]
    again = memory.backfill_employee_tags(employees=employees)
    assert again["updated"] == 0 and again["backup_path"] is None
    memory.rollback_employee_tag_backfill(result["backup_path"])
    assert len(memory.list_employee_entries("alice", "emp-9")) == 1


# ── a3m 技能按 id ─────────────────────────────────────────────


def test_a3m_target_skills_matches_by_employee_id(tmp_path, monkeypatch):
    import src.gateway.a3m as a3m
    from src.gateway.skill_bindings import SkillBindingStore

    path = str(tmp_path / "bindings.json")
    _write_json(path, {"version": 1, "bindings": [
        {"id": "b1", "skill_id": "s1", "employee": "旧名",
         "employee_id": "emp-9", "created_at": "2026-01-01", "created_by": "a"},
        {"id": "b2", "skill_id": "s2", "employee": "同名",
         "employee_id": "emp-other", "created_at": "2026-01-01", "created_by": "a"},
        {"id": "b3", "skill_id": "s3", "employee": "同名",
         "created_at": "2026-01-01", "created_by": "a"},
    ]})
    monkeypatch.setattr(
        a3m, "_target_bots",
        lambda target: [{"name": "同名", "employee_id": "emp-9"}],
    )
    import src.gateway.skill_bindings as bindings_module

    monkeypatch.setattr(
        bindings_module, "SkillBindingStore",
        lambda *a, **k: SkillBindingStore(path),
    )
    skills = a3m._target_skills("alice")
    # b1 按 id 命中（已改名）；b2 id 是别人不串话；b3 旧无 id 按名兼容
    assert {item["skill_id"] for item in skills} == {"s1", "s3"}


# ── 启动迁移编排 ──────────────────────────────────────────────


def test_startup_backfills_all_steps_idempotent(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_ORG_DB", str(tmp_path / "org.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "memory.db"))
    monkeypatch.delenv("JARVIS_IDENTITY_BACKFILL", raising=False)

    from src.ai.employee_store import EmployeeStore
    from src.gateway.skill_bindings import SkillBindingStore
    from src.gateway.task_ledger import TaskLedger
    from src.team.store import SquadTaskStore
    from src.workbench.identity_startup import run_identity_backfills
    from src.workbench.store import WorkbenchStore

    emp_path = str(tmp_path / "jarvis_employees.json")
    _write_json(emp_path, {"version": 1, "employees": {
        "分析师": {"name": "分析师", "employee_id": "", "agents": [], "tasks": []},
    }})
    wb = WorkbenchStore(str(tmp_path / "workbench.db"))
    bot = wb.create_bot("alice", {"name": "分析师"})
    skill_path = str(tmp_path / "bindings.json")
    _write_json(skill_path, {"version": 1, "bindings": [
        {"id": "b1", "skill_id": "s1", "employee": "分析师",
         "created_at": "2026-01-01", "created_by": "alice"},
    ]})
    ledger = TaskLedger(str(tmp_path / "tasks.db"))
    ledger.sync_goal({
        "goal_id": "G1", "state": "running", "natural_language": "做事",
        "tasks": [], "created_at": 1000.0, "owner_account_id": "alice",
        "assigned_employee": "分析师",
    })
    import src.gateway.org as org

    with org._tx() as conn:
        conn.execute(
            "INSERT INTO org_nodes (node_id, account_id, parent_id, kind, name,"
            " description, sort_order, created_at, updated_at, created_by)"
            " VALUES ('n1','alice','','department','部','',0,1,1,'alice')"
        )
        conn.execute(
            "INSERT INTO org_assignments (assignment_id, account_id, node_id,"
            " subject_type, subject_id, subject_label, title, is_lead,"
            " is_primary, reports_to_assignment_id, created_at, updated_at)"
            " VALUES ('a1','alice','n1','employee','分析师','分析师','',0,0,'',1,1)"
        )
    team = SquadTaskStore(str(tmp_path / "team.db"))
    team.create_member("alice", "researcher", "分析师")
    budget_path = str(tmp_path / "budgets.json")
    _write_json(budget_path, {"version": 1, "employees": {
        "分析师": {"policy": {"enabled": True, "calls_limit": 5, "period": "day"},
                   "window": "", "usage": {"calls": 0}},
    }})
    import src.gateway.account_memory as memory

    memory.record_entry_for_owner(
        "alice", "旧记忆", source="employee", tags=["employee:分析师"],
    )

    result = run_identity_backfills(
        employee_store=EmployeeStore(emp_path),
        skill_store=SkillBindingStore(skill_path),
        ledger=ledger,
        team_store=team,
        budget_path=budget_path,
        workbench_store=wb,
    )
    steps = result["steps"]
    assert steps["employees"]["filled"] == ["分析师"]
    assert steps["skill_bindings"]["updated"] == 1
    assert steps["task_ledger"]["updated"] >= 1
    assert steps["org"]["updated"] == 1
    assert steps["team_members"]["updated"] == 1
    assert steps["budget"]["updated"] == 1
    assert steps["memory_tags"]["updated"] == 1
    assert result["changed"] >= 7
    for name in ("skill_bindings", "task_ledger", "org",
                 "team_members", "budget", "memory_tags"):
        assert steps[name]["backup_path"], name
        assert os.path.exists(steps[name]["backup_path"]), name
    # 收敛结果抽查：全部指向 Bot id（权威）
    assert SkillBindingStore(skill_path).list_all()[0]["employee_id"] == bot["id"]
    assert team.list_members("alice")[0]["agent_id"] == bot["id"]
    budget_doc = json.loads(open(budget_path, encoding="utf-8").read())
    assert bot["id"] in budget_doc["employees"]

    # 第二轮幂等：零变更、零新备份
    backups_before = {
        name for name in os.listdir(tmp_path) if ".bak-identity-backfill-" in name
    }
    result2 = run_identity_backfills(
        employee_store=EmployeeStore(emp_path),
        skill_store=SkillBindingStore(skill_path),
        ledger=ledger,
        team_store=team,
        budget_path=budget_path,
        workbench_store=wb,
    )
    assert result2["changed"] == 0
    backups_after = {
        name for name in os.listdir(tmp_path) if ".bak-identity-backfill-" in name
    }
    assert backups_after == backups_before


def test_startup_backfills_disabled_and_missing_files(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_IDENTITY_BACKFILL", "0")
    from src.workbench.identity_startup import run_identity_backfills

    assert run_identity_backfills() == {"enabled": False, "steps": {}}
    monkeypatch.delenv("JARVIS_IDENTITY_BACKFILL")
    monkeypatch.setenv("JARVIS_ORG_DB", str(tmp_path / "org.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "memory.db"))
    result = run_identity_backfills(budget_path=str(tmp_path / "budgets.json"))
    # 全新安装：缺文件跳过、不建空库（employees 路径在 workspace 内除外）
    assert result["steps"]["org"] == {"skipped": "missing"}
    assert result["steps"]["budget"] == {"skipped": "missing"}
    assert not (tmp_path / "org.db").exists()
