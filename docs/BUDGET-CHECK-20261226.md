# 预算核查 2026-12-26

范围：员工/单任务花费硬闸（`src/ai/budget.py`，默认
每员工每天 $5、单任务 $1，Hughes 2026-12-21 批准）+
网关放行面。已查安全未重做：Paperclip budget_policy
阈值判定引擎、存量用量毒化哨兵、员工侧 _safe_policy、
用量账本/CostTracker（usage-ledger-check）、双
CostManager（cost-check）、价格/金额/上限判定
（price/money/limit/cap）。

## 核查结论（真缺陷，探针实证）

- 存量任务策略垃圾崩硬闸：任务 policy="garbage" 或
  cost_limit="nan" 时 get/require_task_budget 抛
  TypeError（员工侧有 _safe_policy，任务侧没有）；
  set_task_budget patch 非 dict、task_id 为 list 也
  str() 化/崩；空 task_id 按默认封顶评估放行。
- 放行巨值落盘毒化：extra_cost=1e308 写盘成功、之后
  每次评估崩 ValueError；存量放行 extra_calls=10**30
  + 十年后到期崩 spend_gate_summary；放行接受 bool
  True 当 $1、extra_calls=1.9 截断 1、list reason
  str() 化、"abc" 裸 ValueError（网关 float()/int()
  强转同类，500 而非 400）。
- 政策形状溢出未转 BudgetError：cost_limit=10**400、
  warn_ratio=10**400 OverflowError；warn_ratio=True
  靠范围检查挡下；enabled="maybe" 静默启用。
- _cost_for_usage 非 dict usage 崩 AttributeError、
  非分桶分支字符串 token 崩 ValueError。

## 修复

新唯一形状权威 `src/common/budget_value.py`（阈值
判定仍归 Paperclip 引擎，不建第二判定）：上限整数/
费用/warn 比例/周期/task_id/放行额度逐项判定，写面
垃圾一律 BudgetError（网关 400）；放行严格数字
（bool/分数/字符串拒绝，费用 ≤1e9、calls ≤1e9、
tokens ≤1e12、时长 ≤720h，reason 单行文本）；
存量放行 extra 逐项判定封顶、合计封顶、到期超过
720h 窗口不生效，手改行不能崩闸也不能永久抬闸；
任务侧同走 _safe_policy(task=True)，存量坏策略退
默认单任务 $1 fail-closed；网关放行面原样传值给
判定，不再 float()/int()/str() 强转。

## 验证

新测先红 5 后绿 5；回归 spend-gate+ratelimit+
budget-check 21 passed（--noconftest 主机高载如实
标注，终态以 CI 为准）；flake8 改动文件净（测试桩
样式整理后）。

## 残留

存量坏行不回写清洗（读面已 fail-closed，删数据待
Hughes 批）；enabled 字符串拼写仍走 bool TS 核，
核心不可用时字符串 enabled 拒绝（真 bool 不受影响）；
context_budget/capacity_budget 令牌预算面不在本批。
如实未验：CI 终态、全量 conftest、常驻旧树未含修复、
真模型。
