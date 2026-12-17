"""S3-4 试点 Bot 本体：「内容巡检」Bot 的角色卡与登记路径。

定版第八节试点 Bot 口径：盯内容生产台账与进度，异常即报；此为
Jarvis 侧的只读巡检用途，与贸易生产线互不隶属、互不指挥。本模块
只负责 **Bot 本体**：

* 角色卡：岗位 = 内容巡检；只读巡检内容生产台账与进度，异常即报；
  不执行任何外部动作（不写台账、不向贸易生产线发任何指令、不接
  询盘、不发消息给贸易侧任何人）。
* 登记：经既有 Bot 创建路径 ``EmployeeStore.create_employee`` 落成
  正式 Bot（幂等：已存在则原样载入，绝不重置）。
* 试用期口径（S3-1 既有机制）：新建 Bot 默认进试用期——本 Bot 不是
  种子管家、也不是仓库内置角色（那两类不进试用期），因此登记时
  **不传** ``probation="promoted"``，由 ``create_employee`` 的默认
  机制写入 ``new_probation_record(origin="created")``，低权限 +
  件件必审，达标后按既有机制逐级放权。

巡检引擎、报告与每日投递在 ``src.tasks.content_patrol``
（LocalScheduler 每日作业），本模块不做调度、不读台账。
"""

from __future__ import annotations

from typing import Any, Dict, List

#: Bot 名（工作台角色卡名，唯一键）。
CONTENT_PATROL_BOT_NAME = "内容巡检"

#: 角色卡正文：岗位 / 节奏 / 边界一次写清，工作台与花名册共用。
CONTENT_PATROL_BOT_ROLE = (
    "岗位：内容巡检。每天只读巡检内容生产台账与进度：算进度对计划、"
    "查停摆、计数对不上与逾期未动，异常即报到机主的默认聊天会话，"
    "报告按日存档可回看。"
    "只读巡检：台账是外部数据源，只许读、绝不写；不执行任何外部动作，"
    "不向贸易生产线发任何指令——本 Bot 与贸易生产线互不隶属、互不指挥。"
    "不接询盘，不对外发送任何消息。"
    "台账读不到或对不上版式时如实写明，绝不编造进度数字。"
)

#: 只读 Bot 不挂任何执行器能力：能力清单为空即无外部动作面，
#: 与角色卡「只读巡检」一致（试用期低权限的底线形态）。
CONTENT_PATROL_BOT_CAPABILITIES: List[str] = []


def content_patrol_bot_spec() -> Dict[str, Any]:
    """返回内容巡检 Bot 的登记规格副本（调用方修改不污染全局）。"""
    return {
        "name": CONTENT_PATROL_BOT_NAME,
        "role_description": CONTENT_PATROL_BOT_ROLE,
        "agent_count": 1,
        "agent_types": ["general"],
        "enable_observability": False,
        "default_capabilities": list(CONTENT_PATROL_BOT_CAPABILITIES),
    }


def ensure_content_patrol_bot(store: Any, owner_account_id: str = "") -> Any:
    """幂等地把「内容巡检」Bot 登记进员工库，返回 Employee。

    走 ``EmployeeStore.create_employee`` 既有创建路径：首次登记按
    S3-1 机制默认进试用期；已存在时原样载入（试用期记录不重置）。
    ``store`` 需提供 ``create_employee``。
    """
    create = getattr(store, "create_employee", None)
    if not callable(create):
        raise TypeError("employee store does not support create_employee")
    spec = content_patrol_bot_spec()
    return create(
        name=spec["name"],
        agent_count=spec["agent_count"],
        agent_types=spec["agent_types"],
        enable_observability=spec["enable_observability"],
        role_description=spec["role_description"],
        default_capabilities=spec["default_capabilities"],
        owner_account_id=str(owner_account_id or ""),
    )
