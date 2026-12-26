# 用量账本核查 2026-12-26

范围：账号用量账本 `src/gateway/account_usage.py`（一行一
调用、actor/key_owner 双维、Space 归属/legacy 认领、Key
归集）+ 进程内计量器 `src/ai/usage_meter.py` + 成本追踪
`src/cost/cost_tracker.py`。财务/记账/升级/selfmod 账本
已由 ledger-check(-b) 做完，其残留点名用量账本。已查
安全未重做：correlation 跨进程幂等（BEGIN IMMEDIATE）、
成员只见本人/根见子树、未定价 cost=None 不记 0、legacy
30 天认领窗口不删、token 计数/金额判定归既有权威
（`limit_value.token_limit_or_none` 1e12 界、
`money_amount`、`count_value`）。

## 核查结论（真缺陷，探针实证）

- `owners="alice"` / `visible_space_ids="space1"` 裸字符串
  逐字拆：alice 本人行消失、账号 `"a"`/Space `"s"` 反而
  命中（与记账 account_ids 同类）。
- 写面形状垃圾落盘或崩：bool token 落 1、1.9 截断、巨值
  崩 SQLite 绑定、负数静默钳 0；list model/session/key/
  space str() 化成 repr 身份、十万字 route_grade 全落盘、
  correlation 换行落盘、`estimated="false"` 读成估算、
  垃圾 key_owner 静默回落 actor 改记账归属、`GLOBAL` 成
  假 Space（legacy 窗口与真 Space 过滤都看不见）。
- 缓存读+写可超总输入（计量器两腿各钳一次）：未缓存
  输入为负，定价负腿。
- 存量坏行毒化整面：text/blob token 行让 summary/events
  `int()` 崩、负行从总量扣减、巨行 SQL SUM 溢出、blob
  actor/model 读回 repr 桶、`estimated="false"` bool()
  读成估算。
- 读面界垃圾崩：key days 字符串/巨值（timedelta 溢出）、
  legacy limit 字符串、claim list space/actor str() 化
  静默认领 0 行、events limit bool 读 1、时间窗倒置
  静默读空。
- 计量器：list model/label str() 化进账、reasoning 标签
  无界、label 桶数无界增长。
- CostTracker：字符串 category 落盘后 to_dict/聚合崩、
  inf 时间戳崩聚合、list metadata 崩 by_model、1e308
  金额两笔导出 Infinity 非法 JSON、更新预算清零
  current_spend/alerts（90/100 花费重设同名预算即绕过
  上限）、recent_alerts 负 limit 切片怪异、CSV 导出
  `=2+5`/`@SUM(1)` 公式注入、垃圾 fmt 静默当 json。

## 修复

新唯一权威 `src/common/usage_value.py`（标签单行有界、
Space global 归 legacy、id 集裸字符串是一个且坏容器
fail-closed 空集、缓存两腿合计不超输入、days 界、存量
token/文本/estimated 清洗）；token 数值界复用既有
`token_limit_or_none`，limit 复用 `clamped_limit`，不建
第二份判定。写面形状垃圾拒写并记健康失败（不阻断对话
主链路口径不变）；读面存量坏行清洗不崩不毒化（SQL
SUM 同口径只计真数 [0,1e12]）；死代码 `_aggregate`
删除（SQL 分组面为唯一权威）。计量器 model/label/
reasoning 同走权威、桶数上限 1000 溢出归 planning。
CostTracker category/period 字符串规范化成枚举、金额
上限 1e12、时间戳 [0,2100]、provider/资源/描述/元数据
形状判定、更新预算保留花费与已发告警、CSV 公式格
加引号前缀、JSON allow_nan=False、垃圾 fmt 拒绝。

登记残留：存量坏行不回写清洗（读面清洗，删数据待
Hughes 批）；存量文本数字 token 读 0（写面已拒新行）；
任务账本不在本批；用量行无单笔冲销面（既有设计）。

## 验证

新测 `tests/test_usage_ledger_check_20261226.py` 先红 8
后绿 8；回归见
JOURNAL-usage-ledger-check-20261226.md。主机高载
--noconftest 轻测，终态以 CI 为准。

未验：CI 终态、常驻旧树未含修复、真模型、真订阅。
