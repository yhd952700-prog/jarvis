"""试点 Bot 登记规格与 ensure 路径唯一权威（backend-five15）。

content_patrol_bot / morning_brief_bot 此前逐字复制同一判定：
规格 dict 形状（只读能力清单副本）与经 ``create_employee``
幂等登记（不传 probation、owner 归一为字符串）。两模块只保留
各自角色卡文案与公开函数名。
"""

from __future__ import annotations

from typing import Any, Dict

from src.common.bot_value import bot_name_or_none, owner_judged, role_or_none, spec_or_none


def pilot_bot_spec(name: str, role_description: str) -> Dict[str, Any]:
    """返回试点 Bot 的登记规格副本（调用方修改不污染全局）。"""
    judged_name = bot_name_or_none(name)
    judged_role = role_or_none(role_description)
    if judged_name is None or judged_role is None:
        raise ValueError("invalid pilot bot name or role_description")
    return {
        "name": judged_name,
        "role_description": judged_role,
        "agent_count": 1,
        "agent_types": ["general"],
        "enable_observability": False,
        "default_capabilities": [],
    }


def ensure_pilot_bot(
    store: Any, spec: Dict[str, Any], owner_account_id: str = ""
) -> Any:
    """幂等地把试点 Bot 登记进员工库，返回 Employee。

    走 ``EmployeeStore.create_employee`` 既有创建路径：首次登记按
    S3-1 机制默认进试用期；已存在时原样载入（试用期记录不重置）。
    ``store`` 需提供 ``create_employee``。
    """
    create = getattr(store, "create_employee", None)
    if not callable(create):
        raise TypeError("employee store does not support create_employee")
    judged = spec_or_none(spec)
    if judged is None:
        raise ValueError("invalid pilot bot spec")
    return create(
        name=judged["name"],
        agent_count=judged["agent_count"],
        agent_types=judged["agent_types"],
        enable_observability=judged["enable_observability"],
        role_description=judged["role_description"],
        default_capabilities=judged["default_capabilities"],
        owner_account_id=owner_judged(owner_account_id),
    )
