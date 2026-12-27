# ROUTER-CHECK 2026-12-26

范围：路由核查。fallback-check 已覆盖 SmartRouter 降级链/规则/
历史与网关 ModelRouter 本体形状，failover/loadbalance 已覆盖
hints/端点/负载均衡，catalog-check 已覆盖目录归属——不重做；
本批查 AI 路由桥（`src/ai/model_router.py` 任务解析/层级偏好/
模型档案/聊天链存量记录/provider 入口旗标）与网关
`RoutingRequest` 残留字段（fallback-check 登记的估算字段面）。

新唯一权威 `src/common/router_value.py`（通用文本/旗标/数值
委托 resilience_value / fallback_value / catalog_value），
探针先实证：

1. **任务类型形状崩/口径分裂**：`route_task(["chat"])` TypeError
   崩主路，`" Chat "` 未知任务（`_is_chat_task` 却认聊天），
   未知 override TypeError 逃逸 `NoModelAvailableError` 回落面，
   `get_profile(list)`/`_is_chat_task(list)` 崩。现同归一
   strip/lower/连字符，垃圾读未知任务/非聊天，override 白名单。
2. **prefer_tier 垃圾静默丢偏好**：`prefer_tier="banana"`/`"LOCAL"`
   照常路由但偏好失效选错层。现枚举判定（值字符串归一），
   垃圾拒绝。
3. **档案构造垃圾骑行**：ModelProfile NaN 成本比较恒 False
   绕过成本上限、字符串延迟迟崩候选过滤、tier/provider/
   capabilities 垃圾照收；TaskProfile 裸串能力逐字拆、NaN
   上限骑行。现构造全判定，provider 归一小写，裸串能力是一个。
4. **聊天链与目录口径分裂**：`_chat_chain_records` 不走
   catalog 判定——`enabled="false"` 进链、`is_default="false"`
   排第一、垃圾行崩整链、`allow_owners="alice"` 逐字拆成
   单字母主体、`allow_unowned="false"` 真值开无主 Key、
   未知归属 str() repr 进链、重 id 重复进回落链。现与
   `catalog_from_store` 同口径：假值不开闸、裸串是一个主体、
   垃圾行跳过、未知归属不进、真 True 默认排第一、重 id
   首条胜；链标签/省档 id 比较不 repr。
5. **provider 入口旗标/显式模型**：`light_first="false"` 真值
   开省档链；显式 `model_id` 垃圾形状骑行进 resolve。现
   light_first 只有真 True，model_id 标签判定拒绝不静默回落。
6. **RoutingRequest 残留字段**：字符串 task_type/preferred_tier
   迟崩 `.value`、裸串能力逐字拆、负数/bool/字符串估算 token
   崩算术或让上下文门失效、context_size 字符串崩比较、
   user/project list、metadata 裸串骑行。现构造全判定
   （枚举成员或值字符串归一、能力集归一、估算严格计数、
   metadata 拷贝防 widen）。

验证：守卫先红 6 后绿 6，见
`tests/test_router_check_20261226.py`；回归 router+fallback+
ai model_router 21 passed，gateway deep+mlops+guard 182 passed
+ 6 红（5 为 fwire venv 缺 rouge_score 环境红、1 为登记文档
未写已补；`--noconftest` 高载如实标注，终态以 CI 为准）。

残留：存量坏行不回写（删数据待 Hughes 批）；ToolRouter/
ChannelRouter 已有判定未重做；成本上限单位口径
（max_cost_per_token 对 cost_per_1k_tokens）既有契约未动。
