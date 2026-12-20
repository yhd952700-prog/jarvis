"""S3-2 试点 Bot 本体：「晨间简报」Bot 的角色卡与登记路径。

定版第六节试点 Bot 口径：每日汇总邮箱、热点成一页简报（询盘除外——
停放冻结，绝不接入）。本模块只负责 **Bot 本体**：

* 角色卡：岗位 = 晨间简报；每日一页；只读汇总，不执行外部动作
  （不发邮件、不发消息、不改日历、不下单、不删除）。
* 登记：经既有 Bot 创建路径 ``EmployeeStore.create_employee`` 落成
  正式 Bot（幂等：已存在则原样载入，绝不重置）。
* 试用期口径（S3-1 既有机制）：新建 Bot 默认进试用期——本 Bot 不是
  种子管家、也不是仓库内置角色（那两类不进试用期），因此登记时
  **不传** ``probation="promoted"``，由 ``create_employee`` 的默认
  机制写入 ``new_probation_record(origin="created")``，低权限 +
  件件必审，达标后按既有机制逐级放权。

每日生成与投递在 ``src.tasks.morning_brief``（LocalScheduler 每日
例程），本模块不做调度、不读任何数据源。
"""

from __future__ import annotations

from typing import Any, Dict, List
from src.ai.pilot_bot import ensure_pilot_bot, pilot_bot_spec

#: Bot 名（工作台角色卡名，唯一键）。
MORNING_BRIEF_BOT_NAME = "晨间简报"

#: 角色卡正文：岗位 / 节奏 / 边界一次写清，工作台与花名册共用。
MORNING_BRIEF_BOT_ROLE = (
    "岗位：晨间简报。每天早上把邮箱、日历、热点和今日待办只读汇总成"
    "一页简报，投递到机主的默认聊天会话，并按日存档可回看。"
    "只读汇总：不发邮件、不发消息、不改日历、不执行任何外部动作；"
    "某个来源未接通或读不到时在简报里如实写明，绝不编造内容。"
    "不接入独立站询盘（停放冻结）。"
)

#: 只读 Bot 不挂任何执行器能力：能力清单为空即无外部动作面，
#: 与角色卡「只读汇总」一致（试用期低权限的底线形态）。
MORNING_BRIEF_BOT_CAPABILITIES: List[str] = []


def morning_brief_bot_spec() -> Dict[str, Any]:
    return pilot_bot_spec(MORNING_BRIEF_BOT_NAME, MORNING_BRIEF_BOT_ROLE)


def ensure_morning_brief_bot(store: Any, owner_account_id: str = "") -> Any:
    return ensure_pilot_bot(store, morning_brief_bot_spec(), owner_account_id)
