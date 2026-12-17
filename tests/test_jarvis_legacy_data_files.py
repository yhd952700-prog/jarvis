"""改名前旧数据文件回退迁移测试（LIUHAO -> JARVIS，宪章决定 1 遗留裁定）。

三处用户数据文件（员工库 / 员工预算表 / 纠正规矩库）改名后只认新名：
老安装的旧文件会被丢弃。本文件钉死回退迁移口径——新文件不存在、
旧文件存在时读旧名、写新名；新文件存在时只认新文件；显式传 path
时不回退（调用方自负）；两边都不在时按空库处理，不建文件。
"""

from __future__ import annotations

import json

import pytest

from src.ai import budget as budget_module
from src.ai import correction_rules as cr
from src.ai.budget import _Store as BudgetStore
from src.ai.correction_rules import CorrectionRuleStore
from src.ai.employee_store import EmployeeStore
from src.common.data_paths import (
    effective_store_read_path,
    legacy_store_filename,
    migrate_legacy_store_file,
)


@pytest.fixture(autouse=True)
def _isolated_workspace(tmp_path, monkeypatch):
    """工作区根指向临时目录；数据根与规矩库显式变量一律清空。"""
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    for name in (
        "JARVIS_DATA_DIR",
        "LIUHAO_DATA_DIR",
        "LIUHAO_WORKSPACE_ROOT",
        "JARVIS_CORRECTION_RULES_DB",
        "LIUHAO_CORRECTION_RULES_DB",
    ):
        monkeypatch.delenv(name, raising=False)
    cr.reset_default_store()
    yield tmp_path
    cr.reset_default_store()


# ─── 共享 helper ───────────────────────────────────────────────


def test_legacy_store_filename_mapping():
    assert legacy_store_filename("jarvis_employees.json") == "liuhao_employees.json"
    assert (
        legacy_store_filename("jarvis_employee_budgets.json")
        == "liuhao_employee_budgets.json"
    )
    assert (
        legacy_store_filename("jarvis_correction_rules.json")
        == "liuhao_correction_rules.json"
    )
    assert legacy_store_filename("goals.json") == "goals.json"


def test_migrate_legacy_store_file_copies_once(tmp_path):
    new_path = tmp_path / "jarvis_employees.json"
    legacy_path = tmp_path / "liuhao_employees.json"
    assert migrate_legacy_store_file(str(new_path), str(legacy_path)) is False
    legacy_path.write_text('{"version": 1}', encoding="utf-8")
    assert migrate_legacy_store_file(str(new_path), str(legacy_path)) is True
    assert new_path.read_text(encoding="utf-8") == '{"version": 1}'
    assert migrate_legacy_store_file(str(new_path), str(legacy_path)) is False
    assert legacy_path.exists()  # 旧文件保留，不删除用户数据


def test_effective_read_path_prefers_new(tmp_path):
    new_path = tmp_path / "new.json"
    legacy_path = tmp_path / "old.json"
    new_path.write_text("new", encoding="utf-8")
    legacy_path.write_text("old", encoding="utf-8")
    assert effective_store_read_path(str(new_path), str(legacy_path)) == str(new_path)
    assert new_path.read_text(encoding="utf-8") == "new"


def test_effective_read_path_migrates_legacy(tmp_path):
    new_path = tmp_path / "new.json"
    legacy_path = tmp_path / "old.json"
    legacy_path.write_text("old", encoding="utf-8")
    assert effective_store_read_path(str(new_path), str(legacy_path)) == str(new_path)
    assert new_path.read_text(encoding="utf-8") == "old"
    assert legacy_path.exists()


def test_effective_read_path_neither_exists(tmp_path):
    new_path = tmp_path / "new.json"
    legacy_path = tmp_path / "old.json"
    assert effective_store_read_path(str(new_path), str(legacy_path)) == str(new_path)
    assert not new_path.exists()


# ─── 员工库 ────────────────────────────────────────────────────


def test_employee_store_reads_legacy_writes_new(tmp_path):
    legacy = tmp_path / "liuhao_employees.json"
    EmployeeStore(path=str(legacy)).create_employee("old-bot")
    assert legacy.exists()

    store = EmployeeStore()
    assert store.path == str(tmp_path / "jarvis_employees.json")
    assert store.list_employees() == ["old-bot"]
    # 纯读已完成一次性迁移复制：新文件在位、内容与旧文件一致、旧文件保留。
    new_path = tmp_path / "jarvis_employees.json"
    assert new_path.exists()
    assert new_path.read_bytes() == legacy.read_bytes()

    loaded = store.load("old-bot")
    assert loaded is not None
    assert loaded.name == "old-bot"
    store.save(loaded)
    assert new_path.exists()
    saved = json.loads(new_path.read_text(encoding="utf-8"))["employees"]
    assert set(saved.keys()) == {"old-bot"}


def test_employee_store_new_wins_over_legacy(tmp_path):
    legacy = tmp_path / "liuhao_employees.json"
    new = tmp_path / "jarvis_employees.json"
    EmployeeStore(path=str(legacy)).create_employee("old-bot")
    EmployeeStore(path=str(new)).create_employee("new-bot")
    assert EmployeeStore().list_employees() == ["new-bot"]
    # 新文件在位时不碰旧文件。
    assert json.loads(legacy.read_text(encoding="utf-8"))["employees"].keys() == {
        "old-bot"
    }


def test_employee_store_neither_is_empty_and_creates_nothing(tmp_path):
    assert EmployeeStore().list_employees() == []
    assert not (tmp_path / "jarvis_employees.json").exists()
    assert not (tmp_path / "liuhao_employees.json").exists()


def test_employee_store_explicit_path_does_not_fall_back(tmp_path):
    legacy = tmp_path / "liuhao_employees.json"
    EmployeeStore(path=str(legacy)).create_employee("old-bot")
    other = tmp_path / "elsewhere.json"
    assert EmployeeStore(path=str(other)).list_employees() == []
    assert not other.exists()


# ─── 员工预算表 ────────────────────────────────────────────────


def _budget_record() -> dict:
    return {
        "policy": {
            "enabled": True,
            "calls_limit": 10,
            "tokens_limit": None,
            "cost_limit": None,
            "period": "day",
        },
        "window": "2026-12-03",
        "usage": {
            "calls": 3,
            "tokens": 0,
            "cost": 0.0,
            "cost_complete": True,
            "cost_unknown_calls": 0,
            "last_source": "dispatch",
            "updated_at": "2026-12-03T00:00:00",
        },
    }


def test_budget_store_reads_legacy_writes_new(tmp_path):
    legacy = tmp_path / "liuhao_employee_budgets.json"
    BudgetStore(path=str(legacy)).write_entry("bot-a", _budget_record())

    store = BudgetStore()
    assert store.path == str(tmp_path / "jarvis_employee_budgets.json")
    assert store.read_entry("bot-a")["policy"]["calls_limit"] == 10
    new_path = tmp_path / "jarvis_employee_budgets.json"
    assert new_path.exists()
    assert json.loads(new_path.read_text(encoding="utf-8"))["employees"].keys() == {
        "bot-a"
    }
    store.write_entry("bot-b", _budget_record())
    assert set(
        json.loads(new_path.read_text(encoding="utf-8"))["employees"].keys()
    ) == {"bot-a", "bot-b"}
    assert "bot-b" not in json.loads(legacy.read_text(encoding="utf-8"))["employees"]


def test_budget_store_new_wins_over_legacy(tmp_path):
    legacy = tmp_path / "liuhao_employee_budgets.json"
    new = tmp_path / "jarvis_employee_budgets.json"
    BudgetStore(path=str(legacy)).write_entry("bot-old", _budget_record())
    BudgetStore(path=str(new)).write_entry("bot-new", _budget_record())
    store = BudgetStore()
    assert store.read_entry("bot-new")["policy"]["calls_limit"] == 10
    assert store.read_entry("bot-old") == {}


def test_budget_store_neither_is_empty(tmp_path):
    assert BudgetStore().read_entry("nobody") == {}
    assert not (tmp_path / "jarvis_employee_budgets.json").exists()


# ─── 纠正规矩库 ────────────────────────────────────────────────


def test_correction_rules_read_legacy_write_new(tmp_path):
    legacy = tmp_path / "liuhao_correction_rules.json"
    CorrectionRuleStore(path=str(legacy)).add_rule(
        "brief-bot", "简报先给结论", source="test", by="owner"
    )

    store = CorrectionRuleStore()
    assert store.path == str(tmp_path / "jarvis_correction_rules.json")
    rules = store.list_rules()
    assert len(rules) == 1
    assert rules[0]["content"] == "简报先给结论"
    new_path = tmp_path / "jarvis_correction_rules.json"
    assert new_path.exists()
    store.add_rule("brief-bot", "标题不超过十个字", source="test", by="owner")
    contents = {
        r["content"]
        for r in json.loads(new_path.read_text(encoding="utf-8"))["rules"]
    }
    assert contents == {"简报先给结论", "标题不超过十个字"}


def test_correction_rules_new_wins_over_legacy(tmp_path):
    legacy = tmp_path / "liuhao_correction_rules.json"
    new = tmp_path / "jarvis_correction_rules.json"
    CorrectionRuleStore(path=str(legacy)).add_rule(
        "brief-bot", "旧规矩", source="test", by="owner"
    )
    CorrectionRuleStore(path=str(new)).add_rule(
        "brief-bot", "新规矩", source="test", by="owner"
    )
    rules = CorrectionRuleStore().list_rules()
    assert [r["content"] for r in rules] == ["新规矩"]


def test_correction_rules_neither_is_empty(tmp_path):
    assert CorrectionRuleStore().list_rules() == []
    assert not (tmp_path / "jarvis_correction_rules.json").exists()


def test_correction_rules_explicit_path_does_not_fall_back(tmp_path):
    legacy = tmp_path / "liuhao_correction_rules.json"
    CorrectionRuleStore(path=str(legacy)).add_rule(
        "brief-bot", "旧规矩", source="test", by="owner"
    )
    other = tmp_path / "elsewhere.json"
    assert CorrectionRuleStore(path=str(other)).list_rules() == []
    assert not other.exists()


# ─── 服务层默认路径也走回退 ────────────────────────────────────


def test_budget_service_layer_uses_legacy(tmp_path):
    legacy = tmp_path / "liuhao_employee_budgets.json"
    BudgetStore(path=str(legacy)).write_entry("bot-a", _budget_record())
    view = budget_module.get_employee_budget("bot-a")
    assert view["configured"] is True
    assert view["policy"]["calls_limit"] == 10
