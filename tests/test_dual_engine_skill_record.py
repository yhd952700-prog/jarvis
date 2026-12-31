"""Skill record judgement: TS sole authority (dual144 A)."""
from __future__ import annotations

import pytest

from src.dual_engine import skill_record as contract
from src.gateway.skill_store import (
    SkillConflict,
    SkillStore,
    normalize_capabilities,
    normalize_description,
    normalize_name,
)


def test_contract_methods_and_envelope():
    assert frozenset({
        "source", "name", "description", "capabilities",
        "str_list", "dependencies", "conflict", "find",
        "create_fields", "package_fields",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_normalize_name_and_description():
    assert normalize_name("  周报   整理 ") == "周报 整理"
    assert normalize_description("  说明 ") == "说明"
    with pytest.raises(ValueError, match="不能为空"):
        normalize_name("   ")
    with pytest.raises(ValueError, match="最多 80"):
        normalize_name("x" * 81)
    with pytest.raises(ValueError, match="最多 2000"):
        normalize_description("x" * 2001)


def test_normalize_capabilities():
    assert normalize_capabilities(None) == []
    assert normalize_capabilities(" file_read ") == ["file_read"]
    assert normalize_capabilities(
        ["a", " a ", "", None, "b"]) == ["a", "b"]
    with pytest.raises(ValueError, match="字符串列表"):
        normalize_capabilities(123)
    with pytest.raises(ValueError, match="最多声明 50"):
        normalize_capabilities([f"c{i}" for i in range(51)])


def test_create_update_and_package_fields(tmp_path):
    store = SkillStore(str(tmp_path / "skills.json"))
    rec = store.create(
        name="周报 整理", description=" 说明 ", source="user",
        author="a" * 90, category="c" * 50,
        capabilities=["file_read", "file_read"],
        declared_permissions=["p", "p", ""],
        dependencies=[{"name": "Base", "version": " >=1 "},
                      {"name": "base", "version": ">=2"},
                      {"name": "", "version": ""}, "junk"],
        import_report=[{"ok": 1}, "junk"] * 30,
        declared_risk=" HIGH ", source_tier=" OWN ",
        metadata={"k": 1}, fmt="", enabled=True,
    )
    assert rec["name"] == "周报 整理"
    assert rec["author"] == "a" * 80
    assert rec["category"] == "c" * 40
    assert rec["capabilities"] == ["file_read"]
    assert rec["declared_permissions"] == ["p"]
    assert rec["dependencies"] == [{"name": "Base", "version": ">=1"}]
    assert len(rec["import_report"]) == 25
    assert rec["declared_risk"] == "high"
    assert rec["source_tier"] == "own"
    assert rec["format"] == "manual"
    assert rec["execution_allowed"] is False
    with pytest.raises(SkillConflict):
        store.create(name="周报 整理")
    with pytest.raises(ValueError, match="未知来源"):
        store.create(name="别的", source="alien")
    assert store.find_by_name(" 周报   整理 ")["id"] == rec["id"]
    upd = store.update(rec["id"], description="新说明")
    assert upd["description"] == "新说明"
    pkg = store.update_package_fields(
        rec["id"], version=" 2.0 ", author="b" * 90,
        dependencies=[{"name": "Dep", "version": ""}],
        category="d" * 50, source_tier=" Third_Party ")
    assert pkg["version"] == "2.0"
    assert pkg["author"] == "b" * 80
    assert pkg["dependencies"] == [{"name": "Dep", "version": ""}]
    assert pkg["category"] == "d" * 40
    assert pkg["source_tier"] == "third_party"
