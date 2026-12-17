"""S3-2 试点 Bot 本体契约：「晨间简报」Bot 角色卡 + 登记 + 试用期口径。

* 经既有创建路径 ``EmployeeStore.create_employee`` 登记为正式 Bot；
* 角色卡写明岗位 = 晨间简报、每日一页、只读汇总不执行外部动作；
* 试用期按 S3-1 既有机制：新建 Bot 默认进试用期（本 Bot 不是种子
  管家也不是仓库内置角色，不许跳过），重复登记不重置试用期记录。
"""
from __future__ import annotations

from src.ai.employee_store import EmployeeStore
from src.ai.morning_brief_bot import (
    MORNING_BRIEF_BOT_NAME,
    ensure_morning_brief_bot,
    morning_brief_bot_spec,
)
from src.ai.probation import probation_state


def _store(tmp_path) -> EmployeeStore:
    return EmployeeStore(path=str(tmp_path / "employees.json"))


def test_bot_registered_with_readonly_role_card(tmp_path):
    store = _store(tmp_path)
    bot = ensure_morning_brief_bot(store, owner_account_id="alice")
    assert bot.name == MORNING_BRIEF_BOT_NAME == "晨间简报"
    assert "岗位：晨间简报" in bot.role_description
    assert "只读汇总" in bot.role_description
    assert "不执行任何外部动作" in bot.role_description
    assert "询盘" in bot.role_description, "角色卡须写明不接入停放冻结的询盘"
    assert list(bot.default_capabilities) == [], "只读 Bot 不挂执行器能力"


def test_new_bot_defaults_to_probation(tmp_path):
    store = _store(tmp_path)
    bot = ensure_morning_brief_bot(store, owner_account_id="alice")
    state = probation_state(bot)
    assert state["state"] == "probation", (
        "晨间简报 Bot 是新建试点 Bot，按 S3-1 机制默认进试用期"
    )
    # 落盘后重新载入，试用期记录还在
    loaded = store.load(MORNING_BRIEF_BOT_NAME)
    assert probation_state(loaded)["state"] == "probation"


def test_ensure_is_idempotent_and_keeps_probation(tmp_path):
    store = _store(tmp_path)
    first = ensure_morning_brief_bot(store, owner_account_id="alice")
    second = ensure_morning_brief_bot(store, owner_account_id="alice")
    assert second.employee_id == first.employee_id
    assert probation_state(second)["state"] == "probation"


def test_spec_is_a_copy():
    spec = morning_brief_bot_spec()
    spec["default_capabilities"].append("shell")
    assert morning_brief_bot_spec()["default_capabilities"] == []
