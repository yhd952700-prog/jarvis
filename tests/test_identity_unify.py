"""身份统一收敛回归：不可变 Agent ID 解析 / 回填 / 回滚 / 重名隔离。

覆盖：旧名与旧 reportsTo「贾维斯」兼容解析、写入存 ID、存量回填
（任务台账 / org / 技能绑定 / employee JSON）备份+回滚、重名员工
不串话（disabled_skills、技能绑定、parent 归一化）。
"""

from __future__ import annotations

import json
import os
import sqlite3

import pytest

from src.workbench.agent_identity import (
    canonical_agent_id,
    resolve_agent_ref,
    resolve_employee_ref,
)
from src.workbench.store import RegistryFieldError, WorkbenchStore


# ── 解析器 ────────────────────────────────────────────────────


def test_resolver_id_wins_over_name_and_jarvis_alias():
    bots = [{"id": "bot-1", "name": "小明"}, {"id": "bot-2", "name": "bot-1"}]
    assert resolve_agent_ref("bot-1", bots).agent_id == "bot-1"
    assert resolve_agent_ref("bot-1", bots).matched_by == "id"
    assert resolve_agent_ref("贾维斯", bots).agent_id == "jarvis"
    assert resolve_agent_ref("Jarvis", bots).agent_id == "jarvis"
    assert resolve_agent_ref(" 小明 ", bots).agent_id == "bot-1"
    assert resolve_agent_ref("不存在", bots).agent_id is None


def test_resolver_duplicate_name_is_ambiguous_never_guesses():
    bots = [{"id": "bot-1", "name": "小明"}, {"id": "bot-2", "name": "小明"}]
    result = resolve_agent_ref("小明", bots)
    assert result.agent_id is None
    assert result.ambiguous is True
    assert set(result.candidate_ids) == {"bot-1", "bot-2"}
    # 按 id 仍精确命中各自
    assert resolve_agent_ref("bot-2", bots).agent_id == "bot-2"


def test_resolver_employee_ref_and_canonical_preference():
    employees = [{"name": "分析师", "employee_id": "emp-9"}]
    assert resolve_employee_ref("分析师", employees).agent_id == "emp-9"
    assert resolve_employee_ref("emp-9", employees).agent_id == "emp-9"
    # Bot 权威优先于 employee 稳定 id
    bots = [{"id": "bot-9", "name": "分析师"}]
    assert canonical_agent_id("分析师", bots=bots, employees=employees).agent_id == "bot-9"
    # 老记录无 employee_id：不冒认
    legacy = [{"name": "老人", "employee_id": ""}]
    result = resolve_employee_ref("老人", legacy)
    assert result.agent_id is None
    assert result.matched_by == "unique_name_no_id"


# ── workbench parent_agent_id 写入归一化 ──────────────────────


@pytest.fixture
def wb(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


def test_parent_legacy_name_and_jarvis_normalized_to_id(wb):
    boss = wb.create_bot("alice", {"name": "主管"})
    child = wb.create_bot("alice", {"name": "成员", "parent_agent_id": "主管"})
    assert child["parent_agent_id"] == boss["id"]
    direct = wb.create_bot("alice", {"name": "直属", "parent_agent_id": "贾维斯"})
    assert direct["parent_agent_id"] == "jarvis"
    updated = wb.update_bot(["alice"], child["id"], {"parent_agent_id": "Jarvis"})
    assert updated["parent_agent_id"] == "jarvis"


def test_parent_duplicate_name_rejected_and_ref_lookup_no_guess(wb):
    wb.create_bot("alice", {"name": "同名"})
    wb.create_bot("alice", {"name": "同名"})
    with pytest.raises(RegistryFieldError):
        wb.create_bot("alice", {"name": "孩子", "parent_agent_id": "同名"})
    assert wb.get_bot_by_ref_unscoped("同名") is None
    assert wb.resolve_bot_ref("同名").ambiguous is True


# ── skill_prompt disabled_skills 名/id ────────────────────────


def _set_disabled(store, bot_id, skills):
    conn = sqlite3.connect(store._db_path)
    try:
        conn.execute(
            "UPDATE bots SET advanced_config = ? WHERE id = ?",
            (json.dumps({"skills_tools": {"disabled_skills": skills}}), bot_id),
        )
        conn.commit()
    finally:
        conn.close()


def test_disabled_skills_by_unique_name_and_by_id_duplicate_isolation(wb, monkeypatch):
    import src.workbench.store as store_module
    from src.ai.skill_prompt import _load_disabled_skills

    monkeypatch.setattr(store_module, "get_workbench_store", lambda: wb)
    unique = wb.create_bot("alice", {"name": "周报助理"})
    _set_disabled(wb, unique["id"], ["skill-a"])
    # 旧调用只给名字：以前查不到，现在唯一名解析命中
    assert _load_disabled_skills("周报助理") == ["skill-a"]
    assert _load_disabled_skills("周报助理", unique["id"]) == ["skill-a"]

    first = wb.create_bot("alice", {"name": "同名"})
    second = wb.create_bot("alice", {"name": "同名"})
    _set_disabled(wb, first["id"], ["skill-first"])
    _set_disabled(wb, second["id"], ["skill-second"])
    # 给 id：只读自己那份，不串话
    assert _load_disabled_skills("同名", first["id"]) == ["skill-first"]
    assert _load_disabled_skills("同名", second["id"]) == ["skill-second"]
    # 只给重名：并集 fail-closed，任一关掉的都不注入
    assert set(_load_disabled_skills("同名")) == {"skill-first", "skill-second"}


def test_render_skill_prompt_binding_id_isolation():
    from src.ai.skill_prompt import render_skill_prompt

    records = [
        {"id": "s1", "name": "技能一", "enabled": True, "content": "正文一"},
        {"id": "s2", "name": "技能二", "enabled": True, "content": "正文二"},
    ]
    bindings = [
        {"employee": "同名", "employee_id": "bot-1", "skill_id": "s1", "created_at": "1"},
        {"employee": "同名", "employee_id": "bot-2", "skill_id": "s2", "created_at": "2"},
        {"employee": "同名", "skill_id": "s2", "created_at": "3"},  # 旧行无 id
    ]
    rendered = render_skill_prompt(
        "同名", records=records, bindings=bindings, disabled_skills=[], agent_id="bot-1"
    )
    assert rendered.included == ["技能一", "技能二"]  # s2 来自无 id 旧行兼容
    # bot-2 的带 id 绑定 s2 不因同名串给 bot-1：去掉旧行后只剩 s1
    rendered = render_skill_prompt(
        "同名", records=records, bindings=bindings[:2],
        disabled_skills=[], agent_id="bot-1",
    )
    assert rendered.included == ["技能一"]


# ── 技能绑定 employee_id 写入 / 回填 / 回滚 ───────────────────


def test_skill_bindings_write_id_backfill_and_rollback(tmp_path):
    from src.gateway.skill_bindings import SkillBindingStore

    path = str(tmp_path / "bindings.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(
            {"version": 1, "bindings": [
                {"id": "b1", "skill_id": "s1", "employee": "分析师",
                 "created_at": "2026-01-01", "created_by": "alice"},
                {"id": "b2", "skill_id": "s1", "employee": "同名",
                 "created_at": "2026-01-01", "created_by": "alice"},
            ]},
            fh, ensure_ascii=False,
        )
    store = SkillBindingStore(path)
    bots = [{"id": "bot-a", "name": "分析师"},
            {"id": "bot-1", "name": "同名"}, {"id": "bot-2", "name": "同名"}]
    result = store.backfill_employee_ids(bots=bots)
    assert result["updated"] == 1
    assert result["skipped_ambiguous"] == 1
    assert result["backup_path"] and os.path.exists(result["backup_path"])
    rows = {row["id"]: row for row in store.list_all()}
    assert rows["b1"]["employee_id"] == "bot-a"
    assert "employee_id" not in rows["b2"]
    # 幂等
    assert store.backfill_employee_ids(bots=bots)["updated"] == 0
    # 回滚恢复旧行
    store.rollback_employee_id_backfill(result["backup_path"])
    rows = {row["id"]: row for row in store.list_all()}
    assert "employee_id" not in rows["b1"]

    # 新写入带 id；同名两位按 id 隔离查询
    store.bind(skill_id="s2", employee="同名", employee_id="bot-1")
    store.bind(skill_id="s3", employee="同名", employee_id="bot-2")
    assert store.skills_for_employee("同名", "bot-1") == ["s1", "s2"] or \
        set(store.skills_for_employee("同名", "bot-1")) == {"s1", "s2"}
    assert "s3" not in store.skills_for_employee("同名", "bot-1")
    assert store.binding("s3", "同名", "bot-1") is None
    assert store.binding("s3", "同名", "bot-2") is not None


# ── employee JSON employee_id 补发 / 回填 / 回滚 ──────────────


def test_employee_store_backfill_save_and_load_by_id(tmp_path):
    from src.ai.employee import Employee
    from src.ai.employee_store import EmployeeStore

    path = str(tmp_path / "jarvis_employees.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(
            {"version": 1, "employees": {
                "老人": {"name": "老人", "employee_id": "", "agents": [], "tasks": []},
                "新人": {"name": "新人", "employee_id": "emp-new", "agents": [], "tasks": []},
            }},
            fh, ensure_ascii=False,
        )
    store = EmployeeStore(path)
    result = store.backfill_employee_ids()
    assert result["filled"] == ["老人"]
    assert result["backup_path"] and os.path.exists(result["backup_path"])
    summaries = {row["name"]: row for row in store.list_summaries()}
    filled_id = summaries["老人"]["employee_id"]
    assert filled_id
    assert summaries["新人"]["employee_id"] == "emp-new"
    assert store.backfill_employee_ids()["filled"] == []
    loaded = store.load_by_id(filled_id)
    assert loaded is not None and loaded.name == "老人"
    assert store.load_by_id("老人") is None  # 名字不冒认 id
    store.rollback_employee_id_backfill(result["backup_path"])
    summaries = {row["name"]: row for row in store.list_summaries()}
    assert summaries["老人"]["employee_id"] == ""

    # save 路径：无 id 对象落盘补发，磁盘已有 id 不被空值覆盖
    emp = Employee(name="散户", agent_count=1, enable_observability=False)
    assert emp.employee_id == ""
    store.save(emp)
    assert emp.employee_id
    summaries = {row["name"]: row for row in store.list_summaries()}
    assert summaries["散户"]["employee_id"] == emp.employee_id


# ── 任务台账 assignee id ──────────────────────────────────────


def _goal(goal_id, **extra):
    entry = {
        "goal_id": goal_id,
        "state": "running",
        "natural_language": "做事",
        "tasks": [],
        "created_at": 1000.0,
        "owner_account_id": "alice",
    }
    entry.update(extra)
    return entry


def test_task_ledger_prefers_employee_id_and_backfill_rollback(tmp_path):
    from src.gateway.task_ledger import TaskLedger, _resolve_assignee

    assert _resolve_assignee(
        {"assigned_employee": "分析师", "assigned_employee_id": "emp-9"}
    ) == ("employee", "emp-9", "分析师")
    # 旧记录只有名字：兼容沿用名字
    assert _resolve_assignee({"assigned_employee": "分析师"}) == (
        "employee", "分析师", "分析师",
    )

    ledger = TaskLedger(str(tmp_path / "tasks.db"))
    ledger.sync_goal(_goal(
        "G-NEW", assigned_employee="分析师", assigned_employee_id="emp-9",
        tasks=[{"id": "s1", "name": "执行", "status": "running",
                "assigned_employee": "分析师", "assigned_employee_id": "emp-9"}],
    ))
    ledger.sync_goal(_goal("G-OLD", assigned_employee="分析师"))
    ledger.sync_goal(_goal("G-DUP", assigned_employee="同名"))
    items = {item["goal_id"]: item for item in ledger.list_tasks(limit=10)["items"]}
    assert items["G-NEW"]["assignee"] == {
        "type": "employee", "id": "emp-9", "name": "分析师",
    }
    assert items["G-OLD"]["assignee"]["id"] == "分析师"  # 旧行待回填

    bots = [{"id": "bot-a", "name": "分析师"},
            {"id": "bot-1", "name": "同名"}, {"id": "bot-2", "name": "同名"}]
    result = ledger.backfill_assignee_ids(bots=bots)
    assert result["updated"] >= 1
    assert result["skipped_ambiguous"] >= 1
    assert os.path.exists(result["backup_path"])
    items = {item["goal_id"]: item for item in ledger.list_tasks(limit=10)["items"]}
    assert items["G-OLD"]["assignee"]["id"] == "bot-a"
    assert items["G-OLD"]["assignee"]["name"] == "分析师"
    assert items["G-DUP"]["assignee"]["id"] == "同名"  # 重名不猜
    assert items["G-NEW"]["assignee"]["id"] == "emp-9"  # 真 id 不动
    # 幂等 + 回滚
    assert ledger.backfill_assignee_ids(bots=bots)["updated"] == 0
    ledger.rollback_assignee_backfill(result["backup_path"])
    items = {item["goal_id"]: item for item in ledger.list_tasks(limit=10)["items"]}
    assert items["G-OLD"]["assignee"]["id"] == "分析师"


# ── org subject_agent_id ──────────────────────────────────────


def test_org_clean_subject_and_backfill_rollback(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_ORG_DB", str(tmp_path / "org.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))

    from src.ai.employee_store import EmployeeStore

    emp_store = EmployeeStore()
    analyst = emp_store.create_employee("analyst", role_description="数据分析")

    import src.gateway.org as org

    # 按名写入解析出 employee 稳定 id；按 id 写入名字作展示兼容
    kind, subject_id, _label, agent_id = org._clean_subject("employee", "analyst")
    assert (kind, subject_id) == ("employee", "analyst")
    assert agent_id == analyst.employee_id
    kind, subject_id, _label, agent_id = org._clean_subject(
        "employee", analyst.employee_id
    )
    assert subject_id == "analyst" and agent_id == analyst.employee_id

    # 存量旧行（subject_agent_id 空）回填 + 回滚
    with org._tx() as conn:
        conn.execute(
            "INSERT INTO org_nodes (node_id, account_id, parent_id, kind, name,"
            " description, sort_order, created_at, updated_at, created_by)"
            " VALUES ('n1', 'boss', '', 'department', '数据部', '', 0, 1, 1, 'boss')"
        )
        conn.execute(
            "INSERT INTO org_assignments (assignment_id, account_id, node_id,"
            " subject_type, subject_id, subject_label, title, is_lead,"
            " is_primary, reports_to_assignment_id, created_at, updated_at)"
            " VALUES ('a1', 'boss', 'n1', 'employee', 'analyst', 'analyst',"
            " '', 0, 0, '', 1, 1)"
        )
    employees = [{"name": "analyst", "employee_id": analyst.employee_id}]
    result = org.backfill_subject_agent_ids(employees=employees)
    assert result["updated"] == 1
    assert result["backup_path"] and os.path.exists(result["backup_path"])
    with org._tx() as conn:
        row = conn.execute(
            "SELECT subject_id, subject_agent_id FROM org_assignments"
            " WHERE assignment_id = 'a1'"
        ).fetchone()
    assert row["subject_id"] == "analyst"  # 旧字段保留
    assert row["subject_agent_id"] == analyst.employee_id
    assert org.backfill_subject_agent_ids(employees=employees)["updated"] == 0
    org.rollback_subject_agent_backfill(result["backup_path"])
    with org._tx() as conn:
        row = conn.execute(
            "SELECT subject_agent_id FROM org_assignments"
            " WHERE assignment_id = 'a1'"
        ).fetchone()
    assert row["subject_agent_id"] == ""
