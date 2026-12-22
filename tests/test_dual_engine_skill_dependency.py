"""Skill dependency judgement: TS sole authority (dual143 A)."""
from __future__ import annotations

import pytest

from src.dual_engine import skill_dependency as contract
from src.gateway.skill_import import (
    SkillImportError,
    normalize_dependencies,
)
from src.gateway.skill_packages import (
    check_dependencies,
    dependency_problems,
    find_dependents,
)


class _Store:
    def __init__(self, records):
        self._records = records

    def list_records(self):
        return list(self._records)


def test_contract_methods_and_envelope():
    assert frozenset({"normalize", "check", "dependents"}) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_normalize_forms_and_dedup():
    assert normalize_dependencies(None) == []
    assert normalize_dependencies([
        "基础技能",
        "Range>=1.2,<2.0",
        {"name": "Dict", "version": "1.2.0"},
        {"name": "Min", "min_version": ">=0.5"},
        "range>=9.9",
    ]) == [
        {"name": "基础技能", "version": ""},
        {"name": "Range", "version": "<2.0,>=1.2"},
        {"name": "Dict", "version": ">=1.2.0"},
        {"name": "Min", "version": ">=0.5"},
    ]


def test_normalize_rejections():
    cases = [
        ("不是列表", "必须是列表"),
        (["a,b"], "依赖声明无法解析"),
        ([123], "依赖声明无法解析：123"),
        ([{"version": ">=1.0"}], "缺少技能名"),
        ([{"name": "x", "version": "abc"}], "版本约束无法解析：「abc」"),
        (["x>=abc"], "版本约束无法解析：「>=abc」"),
        ([f"s{i}" for i in range(21)], "依赖声明过多（21 条"),
    ]
    for raw, frag in cases:
        with pytest.raises(SkillImportError) as ei:
            normalize_dependencies(raw)
        assert frag in str(ei.value)


def test_check_dependencies_statuses():
    store = _Store([
        {"id": "1", "name": "Base", "version": "1.5"},
        {"id": "2", "name": "NoVer", "version": ""},
        {"id": "3", "name": "base", "version": "2.5"},
    ])
    rows = check_dependencies([
        {"name": "BASE", "version": ">=2.0"},
        {"name": "NoVer", "version": ""},
        {"name": "Ghost", "version": ">=1.0"},
        {"name": "Base", "version": ">=9.0"},
        {"name": "Base", "version": ">=abc"},
    ], store)
    assert [r["status"] for r in rows] == [
        "satisfied", "satisfied", "missing",
        "version_unmet", "version_unmet",
    ]
    assert rows[0]["installed_version"] == "2.5"
    assert "无法与要求" in rows[4]["note"]
    problems = dependency_problems(
        [{"name": "Ghost", "version": ""}], store)
    assert problems == ["依赖的技能「Ghost」还没有安装。"]
    excluded = check_dependencies(
        [{"name": "Base", "version": ">=2.0"}], store,
        exclude_skill_id="3")
    assert excluded[0]["installed_version"] == "1.5"
    assert excluded[0]["status"] == "version_unmet"


def test_find_dependents():
    store = _Store([
        {"id": "1", "name": "A",
         "dependencies": [{"name": "Base"}, {"name": "base"}]},
        {"id": "2", "name": "B", "dependencies": [{"name": "Other"}]},
        {"id": "3", "name": "Base", "dependencies": [{"name": "BASE"}]},
    ])
    assert find_dependents("base", store) == [
        {"skill_id": "1", "name": "A"},
        {"skill_id": "3", "name": "Base"},
    ]
    assert find_dependents("base", store, exclude_skill_id="3") == [
        {"skill_id": "1", "name": "A"},
    ]
