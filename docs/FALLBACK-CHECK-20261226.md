# FALLBACK-CHECK 2026-12-26

范围：降级核查。resilience-check 已覆盖 fallback 本体构造/缓存/
降级链/retry/rate/bulkhead，failover-check 已覆盖 hints/端点/
负载均衡——不重做；本批查模型降级链（网关 RouteResult/
RoutingDecision/SmartRouter 规则与 get_fallback、AI 路由链消费面）
与降级适配器（connectivity 连通性监视、local_model 本地模型）
的配置/身份/旗标/计数形状。连通性与本地模型可用性判定仍归
TS core，本批只判 Python 适配器形状。

新唯一权威 `src/common/fallback_value.py`（通用文本/旗标/数值
委托 `resilience_value`），探针先实证：

1. **降级链裸串逐字拆 + 垃圾骑行**：`fallback_models="abc"`
   读成 a/b/c 三个模型，`[42]` 在消费面 `",".join` 崩主路，
   重复项重复解析、无界。现裸串是一个模型、去重保序、封顶
   32、非字符串拒绝；AI 路由消费面清洗存量形状（垃圾跳过、
   排除选中），join 不崩。
2. **路由结果/决策垃圾**：reason list/int 崩 repr、metadata
   裸串、estimated NaN/负数、confidence NaN/5/True 全照收。
   现构造全判定，metadata 拷贝防外部 widen。
3. **规则假值开闸**：`enabled="false"` 的规则照样钉选模型，
   condition 返回 `"false"` 照样命中，`stop_processing="false"`
   照样停。现写面旗标须真 bool，裁定面只认真 True（存量篡改
   同口径）；priority 字符串/NaN 迟崩排序、action 垃圾迟崩
   route，现构造判定（strategy/pinned/stop 形状），存量垃圾
   strategy 回默认、pinned 非字符串忽略，不崩 route。
4. **least-loaded 降级链含选中自身**：others[1:5] 在计数
   增一后排序，选中模型可进自己的降级链且挤掉真备用。
   现先排除选中再排序取四。
5. **路由器本体形状**：default_strategy 字符串崩 `.value`、
   add_model/add_rule 非对象崩、remove/get_fallback list id
   unhashable 崩、规则表无界。现策略精确字符串规范化、对象
   与 id 判定、规则封顶 1000；网关 ModelRouter 同口径，
   route 入参裸串是一个条目（不逐字/子串匹配）、
   prefer_recent 假值不开闸、历史 limit 负数/字符串/浮点
   判定且返回拷贝（原返回活体别名）。
6. **连通性降级适配器**：timeout 字符串/NaN、max_age NaN
   骑行、非 callable 探针冒充离线、探针返回 `"false"` 报
   在线、force="false" 真重探、异常详情无界多行骑行进状态
   面。现构造/调用判定，探针只认真 True，详情单行有界。
7. **本地模型降级适配器**：model_path/ollama_model/base_url
   list/int repr 骑行，prompt 非字符串崩 strip，max_tokens
   字符串/负数/巨值骑行进生成，Ollama 返回非字符串/空照报
   成功。现配置/ prompt/max_tokens 判定，空返回诚实
   empty_response，探针详情单行有界。stub 仍只显式请求、
   永不静默替代真模型（既有口径不变）。

验证：守卫先红 6 后绿 6，见
`tests/test_fallback_check_20261226.py`；回归 SmartRouter+
降级链契约 22 passed（`--noconftest` 高载如实标注，终态以
CI 为准）；offline 测高载超时未终态（8 点），不报绿。

残留：存量坏行不回写（删数据待 Hughes 批）；RoutingRequest
估算字段形状归请求面未重做；负载计数存量垃圾未清洗。
