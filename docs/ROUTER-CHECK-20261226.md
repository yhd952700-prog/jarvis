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

## 续批 b（ChannelRouter 残留面）

前批登记 ToolRouter/ChannelRouter「已有判定」——复探 ChannelRouter
仍有真缺陷，判定扩唯一权威 `src/common/router_value.py`
（route_id/attachment_refs/message_text/ttl/epoch/max_seen）：

1. **路由身份 repr**：conversation_id/space_id 容器 `str()` 成
   身份（`['g']`/`{'x': 1}` 照绑照路由）。现单行判定拒绝。
2. **去重键口径分裂**：normalize 写面 strip，complete/release/
   seed 不判定——带空格 complete 永远 False（claim 永不完成、
   LRU 淘汰卡死），容器键 unhashable 崩，seed 垃圾身份/时间/
   TTL 照存。现三面同判定，读面垃圾读 False 不崩。
3. **附件逐字拆**：attachment_refs 裸串拆单字、容器/数字照收；
   metadata 非 mapping 静默跳过密钥检查、非文本键 str() 判。
   现裸串是一个、逐个判定，metadata 形状+密钥键判定，
   错误文案不回吐键。
4. **TTL/now 垃圾**：NaN/inf/负/字符串 TTL 与 now 照存迟崩
   过期比较。现有限有界判定。
5. **直构垃圾骑行**：NormalizedInbound/OutboundEnvelope 容器
   身份、duplicate="false"、max_seen 字符串迟崩。现构造判定。
6. **投递/回复锁**：record_delivery 列表 status unhashable 崩、
   delivery_status 容器崩、check_reply_lock 裸串三字冒充三元组
   且错误回吐 repr。现判定，垃圾读 unknown/锁不匹配。

验证：守卫先红 5 后绿 5，见
`tests/test_router_check_b_20261226.py`；回归 router 前批+
openclaw ports/default-on/risk-fusion2 共 68 passed
（`--noconftest` 高载如实标注，终态以 CI 为准）。
残留：存量坏行不回写（删数据待 Hughes 批）；ToolRouter
执行包面未重做。

## 续批 c（路由质量账 + ToolRouter 残留面）

前批登记 ToolRouter「已有判定」——复探路由质量账
（`src/ai/routing_quality.py`）与 ToolRouter 构造/执行包仍有
真缺陷，判定扩唯一权威 `src/common/router_value.py`
（grade/outcome_flag/savings_or_none/state_path）：

1. **假值旗标计成功/升档**：`success="false"` 真值计一次
   成功、`escalated="false"` 计一次升档，质量线被假数据
   污染。现只有真 bool，垃圾拒绝不入账。
2. **垃圾 grade 落 hard 桶**：容器/`"LIGHT"`/`"banana"` 全
   静默落 hard，轻档质量样本丢失。现 light/hard/pinned
   归一判定，垃圾拒绝。
3. **节省形状骑行**：bool/字符串节省照入账、NaN 节省入账
   毒化累积。现 None=未知价、有限真数有界才入账。
4. **账本路径容器崩**：list path 裸 TypeError。现真文本/
   PathLike 判定 ValueError；light_allowed 既有 fail-open
   聊天契约不变。
5. **ToolRouter 垃圾注册表迟崩**：`ToolRouter(None).route`
   AttributeError；执行包 action_id 容器照进返回包。现
   构造判定注册表面，action_id 标签判定垃圾不进包。

验证：守卫先红 5 后绿 5，见
`tests/test_router_check_c_20261226.py`；回归 router 前批+
tool_registry/tool_check 37 passed，dual routing-quality+
cost-routing 9 passed（`--noconftest` 高载如实标注，终态
以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写（删数据待 Hughes 批）；质量判定
本体仍归 TS 核心未动。未验：CI 终态、全量 conftest、
常驻旧树、真模型路由。
