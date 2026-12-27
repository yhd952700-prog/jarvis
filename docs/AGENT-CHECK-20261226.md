# AGENT-CHECK 20261226
智能体残留面（lifecycle-check 已覆盖 execute/checkpoint/recover，delegate/dispatch/kernel 未重做）：agent 绑定面（AgentMemory/AgentPolicy/economy_inputs）+ 权威注册表（agent_registry/require_agent）。
唯一权威 `src/common/agent_value.py`（principal 委托 principal_names、scope 委托 identity_value、单行文本委托 profile_value、金额委托 money_amount）。

真缺陷与修复（探针先实证，守卫先红6后绿6）：
1. 容器 principal 成记忆标签 `agent:['alice']` repr 身份、容器 space_id 骑行、裸串 tags 逐字拆、unhashable tags 崩、容器 key/tier 骑行。现直构+变异同判定，写面 ValueError、读面回 None/{}，裸串一个标签。
2. 裸串 capabilities 逐字拆成单字能力；容器 action/risk/required/NaN estimated_cost/垃圾 resource 骑行进策略引擎（list risk 绕 HIGH/CRITICAL 主权门）。现判定拒绝，risk 归一、scope L0..L7。
3. `is_allowed` 返回真值字符串 `"false"`。现只有真 True。
4. economy_inputs 垃圾 token `int()` 强转（"5"/True 照算、NaN 崩后静默省略成本）、容器 principal 配额查找崩后省略、垃圾 principal 还能拿 system 配额。现垃圾形状省略对应侧、垃圾 principal 无配额归属、价格/可用额有限判定。
5. 注册表 `str()` 化：`__str__` 返回 jarvis 的对象冒充贾维斯、checker 返回 `"false"` 放行幽灵员工、容器 db_path 崩、错误 repr 骑行。现 id 只认有界单行字符串、存在性只有真 True、db_path 判定回落默认。

验证：守卫6 + agent_bindings/quota/model_pricing 回归69 passed（--noconftest 高载标注，CI终局）。

## 续批 20261227 员工本体面
Employee 构造/任务/目标计数残留（20261226 绑定/注册表面未重做）：容器 name 成员工、agent_count 串崩/bool/0/负数照收、裸串 agent_types/capabilities 逐字拆、model/owner 容器 str() 骑行 secret、last_activity list 崩、record_activity 容器描述骑行+NaN 时刻、add_task 容器描述/串 priority/裸串 depends、目标完成重复计数、容器 goal_id 照收、add_tasks/distribute 垃圾行崩。现判定扩唯一权威 agent_value（name/count/text/activity/priority/epoch/prompts），垃圾 name 拒绝、其余清洗/钳位、目标终态只计一次。
验证：守卫先红5后绿6；回归 ai_employee+agent-check 双批 15 passed（--noconftest 高载标注，CI终局）；ruff F,E9 净。
