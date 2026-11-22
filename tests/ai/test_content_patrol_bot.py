"""S3-4 试点 Bot 本体契约：「内容巡检」Bot 角色卡 + 登记 + 试用期口径。

* 经既有创建路径 ``EmployeeStore.create_employee`` 登记为正式 Bot；
* 角色卡写明岗位 = 内容巡检、只读巡检、不执行外部动作、不向贸易
  生产线发指令（互不隶属、互不指挥）、不接询盘；
* 试用期按 S3-1 既有机制：新建 Bot 默认进试用期（本 Bot 不是种子
  管家也不是仓库内置角色，不许跳过），重复登记不重置试用期记录。
"""
from __future__ import annotations

from src.ai.content_patrol_bot import (
    CONTENT_PATROL_BOT_NAME,
    content_patrol_bot_spec,
    ensure_content_patrol_bot,
)
from src.ai.employee_store import EmployeeStore
from src.ai.probation import probation_state


def _store(tmp_path) -> EmployeeStore:
    return EmployeeStore(path=str(tmp_path / "employees.json"))


def test_bot_registered_with_readonly_role_card(tmp_path):
    store = _store(tmp_path)
    bot = ensure_content_patrol_bot(store, owner_account_id="alice")
    assert bot.name == CONTENT_PATROL_BOT_NAME == "内容巡检"
    assert "岗位：内容巡检" in bot.role_description
    assert "只读巡检" in bot.role_description
    assert "绝不写" in bot.role_description, "角色卡须写明台账只读、绝不写"
    assert "互不隶属、互不指挥" in bot.role_description
    assert "不接询盘" in bot.role_description
    assert list(bot.default_capabilities) == [], "只读 Bot 不挂执行器能力"


def test_new_bot_defaults_to_probation(tmp_path):
    store = _store(tmp_path)
    bot = ensure_content_patrol_bot(store, owner_account_id="alice")
    state = probation_state(bot)
    assert state["state"] == "probation", (
        "内容巡检 Bot 是新建试点 Bot，按 S3-1 机制默认进试用期"
    )
    loaded = store.load(CONTENT_PATROL_BOT_NAME)
    assert probation_state(loaded)["state"] == "probation"


def test_ensure_is_idempotent_and_keeps_probation(tmp_path):
    store = _store(tmp_path)
    first = ensure_content_patrol_bot(store, owner_account_id="alice")
    second = ensure_content_patrol_bot(store, owner_account_id="alice")
    assert second.employee_id == first.employee_id
    assert probation_state(second)["state"] == "probation"


def test_spec_is_a_copy():
    spec = content_patrol_bot_spec()
    spec["default_capabilities"].append("shell")
    assert content_patrol_bot_spec()["default_capabilities"] == []
