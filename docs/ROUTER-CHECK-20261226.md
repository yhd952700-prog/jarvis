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

## 续批 d（难度路由 + 网络总线 + 设备响铃残留面，2026-12-27）

前批已覆盖 SmartRouter/model_gateway/chat_chain/RoutingRequest/
ChannelRouter/ToolRouter/路由质量账；candidate-check 已覆盖
auto_pick、notify-check 已覆盖通知中心——不重做。本批查残留
路由面：`reasoned_reply` 难度路由已保存模型记录、kernels
network Route/Message/总线 route、gateway a2b 设备响铃路由。
判定扩唯一权威 `src/common/router_value.py`
（saved_model_record/priority/retry_count/headers/scope_or_none/
device_record），探针先实证：

1. **难度路由假开/容器匹配**：`enabled="false"` 的已保存模型
   照样被难度路由选中；容器 id/model/name `str()` repr 后
   子串匹配进路由（`model=["muse-wonder"]` 命中），十万字 id
   照进 model_id。现记录判定：enabled 只有真 True/缺省算开，
   id 有界单行标签，name/model 垃圾读空不匹配，垃圾记录
   容器读无已保存模型不崩。
2. **网络消息/路由垃圾骑行迟崩**：Message 容器 destination/
   裸串 headers/bool retry/字符串 max_retries 照收，字符串
   protocol 迟崩 `.value`；from_dict 非 mapping AttributeError、
   容器 protocol 错误回吐 repr；Route 容器 id/字符串 priority
   照收、add_route 排序 TypeError；`_is_valid_scope` unhashable
   崩；route() 容器 destination/metadata 崩；get_adapter
   unhashable 崩；历史错误回吐异常原文。现构造全判定（枚举
   值字符串归一），from_dict 中性 ValueError，构造后篡改
   route() fail-closed FAILED，垃圾查找读空，错误只留类型名。
3. **设备响铃假 active/垃圾行崩**：`active="false"` 真值抢
   响铃压过真 active 设备；垃圾设备行 AttributeError 崩整个
   响铃决定；容器 account/title/body `str()` repr 进 owner/
   通知。现 account/title/body 判定拒绝容器，设备行判定
   （active 只有真 True、device_id/last_seen 有界标签），
   垃圾行跳过不响不崩，存量状态形状垃圾不崩不回写。

验证：守卫先红 3 后绿 3，见
`tests/test_router_check_d_20261227.py`；回归 router 前三批+
本批+network+reasoned_reply 66 passed（`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）；难度判定本体归 TS 核心未动。未验：
CI 终态、全量 conftest、常驻旧树、真模型/真设备/Windows。

## 续批 e（敏感任务本地路由残留面，2026-12-27）

前批已覆盖 SmartRouter/model_gateway/ChannelRouter/ToolRouter/
路由质量账/难度路由/网络总线/设备响铃——不重做。本批查
`src/ai/sensitive_routing.py`（敏感任务只走本机、绝不云回落）。
判定扩唯一权威 `src/common/router_value.py`
（sensitivity_mark/sensitivity_from_mapping/model_names/
audit_event），探针先实证：

1. **高敏感标记不认改走云端**：`sensitivity="high"`/
   `"confidential"`/`1` 读非敏感。现高敏感词表+真 True/1
   算敏感，假值永不算；循环/evil metadata 不崩路由。
2. **本地模型假可用**：fetch 裸串逐字拆成单字模型照报
   available；OllamaStatus 裸串 models 同样、垃圾 state
   迟崩 payload。现裸串是一个模型、垃圾行跳过、state
   枚举判定、models 严格判定。
3. **installed 假值读已装**：`installed="false"` 真值；
   非 callable fetch/容器 base_url 崩。现只有真 True，
   垃圾 fail-closed 读未装/未运行。
4. **审计 secret 骑行无界**：record_audit 原样存+打日志、
   无界增长、读面浅拷贝可改。现 secret 键丢弃、有界
   1000、读面拷贝、非 dict 拒绝。

验证：守卫先红 4 后绿 4，见
`tests/test_router_check_e_20261227.py`；回归 router
a–e 23 passed + sensitive s3-3 含本批 18 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 Ollama/真模型、Windows。
