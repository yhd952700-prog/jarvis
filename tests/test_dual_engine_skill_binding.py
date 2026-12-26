"""Dual-engine 298th batch A: skill binding
judgement sole authority is the TS core
(skill.binding)."""
import json

import pytest

from src.gateway.skill_bindings import (
    SkillBindingConflict,
    SkillBindingStore,
)


def _store(tmp_path, rows=None):
    path = tmp_path / "bindings.json"
    if rows is not None:
        path.write_text(json.dumps(
            {"version": 1, "bindings": rows}), encoding="utf-8")
    return SkillBindingStore(str(path)), path


def test_contract_registered():
    from src.dual_engine import skill_binding_judgement as contract
    from src.dual_engine.protocol import METHOD_SCHEMAS

    assert "skill.binding" in METHOD_SCHEMAS
    assert frozenset({"skill_binding"}) == contract.METHODS


def test_bind_idempotent_and_backfill_id(tmp_path):
    store, path = _store(tmp_path, [
        {"id": "b1", "skill_id": "s1", "employee": "Ada",
         "employee_id": "", "created_at": "2026-01-01",
         "created_by": "root"},
    ])
    row = store.bind(skill_id=" s1 ", employee=" ada ",
                     actor="x" * 200, employee_id=" emp-1 ")
    assert row["id"] == "b1"
    assert row["employee_id"] == "emp-1"
    assert row["created_by"] == "root"
    again = store.bind(skill_id="s1", employee="Other",
                       employee_id="emp-1")
    assert again["id"] == "b1"
    fresh = store.bind(skill_id="s2", employee="Bob",
                       employee_id="e" * 200)
    assert len(fresh["employee_id"]) == 128
    assert fresh["created_by"] == "unknown"
    with pytest.raises(SkillBindingConflict):
        store.bind(skill_id=" ", employee="Bob")
    with pytest.raises(SkillBindingConflict):
        store.bind(skill_id="s3", employee=" ")
    assert json.loads(path.read_text(encoding="utf-8"))["bindings"]


def test_queries_matching_rules(tmp_path):
    store, _ = _store(tmp_path, [
        {"skill_id": "s2", "employee": "Ada",
         "employee_id": "emp-1", "created_at": "2026-01-02"},
        {"skill_id": "s1", "employee": "ada",
         "employee_id": "", "created_at": "2026-01-01"},
        {"skill_id": "s1", "employee": "Bob",
         "employee_id": "emp-2", "created_at": "2026-01-03"},
        "junk",
        {"skill_id": "s1", "employee": "Ada",
         "employee_id": "emp-9", "created_at": "2026-01-04"},
    ])
    assert [r["skill_id"] for r in store.list_all()] == [
        "s1", "s2", "s1", "s1"]
    assert store.employees_for_skill("s1") == ["Ada", "Bob", "ada"]
    # Id given: rows with an id match only by id; legacy
    # no-id row still matches by name.
    assert store.skills_for_employee("Ada", "emp-1") == ["s1", "s2"]
    assert store.skills_for_employee("Ada") == ["s1", "s2"]
    assert store.skills_for_employee("", "") == []
    assert store.binding("s1", "Bob", "emp-2")["employee"] == "Bob"
    assert store.binding("s9", "Bob") is None


def test_unbind_remove_rename(tmp_path):
    store, _ = _store(tmp_path, [
        {"skill_id": "s1", "employee": "Ada",
         "employee_id": "", "created_at": "2026-01-01"},
        {"skill_id": "s1", "employee": "ADA",
         "employee_id": "", "created_at": "2026-01-02"},
        {"skill_id": "s2", "employee": "ada",
         "employee_id": "emp-1", "created_at": "2026-01-03"},
        "junk",
    ])
    assert store.unbind(skill_id="s1", employee="") is None
    removed = store.unbind(skill_id="s1", employee="ada")
    # Legacy quirk: every match removed, last match returned.
    assert removed["employee"] == "ADA"
    assert store.rename_employee("ada", "Grace") == 1
    assert store.rename_employee("Grace", "Grace") == 0
    assert store.rename_employee("", "X") == 0
    # unbind already dropped the non-dict row on write.
    assert store.remove_skill("s2") == 1
    assert store.list_all() == []


def test_remove_employee_bindings_clears_only_that_employee(tmp_path):
    store, _ = _store(tmp_path, [
        {"skill_id": "s1", "employee": "Ada", "employee_id": "emp-1",
         "created_at": "2026-01-01"},
        {"skill_id": "s2", "employee": "Ada", "employee_id": "emp-1",
         "created_at": "2026-01-02"},
        {"skill_id": "s1", "employee": "Bob", "employee_id": "emp-2",
         "created_at": "2026-01-03"},
    ])
    assert store.remove_employee_bindings("Ada", "emp-1") == 2
    assert store.skills_for_employee("Ada", "emp-1") == []
    assert store.skills_for_employee("Bob", "emp-2") == ["s1"]
    # 同名重建不继承：再清一次零条
    assert store.remove_employee_bindings("Ada", "emp-1") == 0


def test_employee_lifecycle_wiring_guards():
    import pathlib
    src = pathlib.Path("src/gateway/ai_management.py").read_text(
        encoding="utf-8")
    assert "remove_employee_bindings(" in src
    assert "rename_employee(old_name, candidate)" in src
