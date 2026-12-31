# 成本核查 2026-12-26

范围：双 CostManager（`src/cost/cost_manager.py` +
`src/sre/cost/cost_manager.py`）记录/政策/预算判定面。
已查安全未重做：用量账本+CostTracker（usage-ledger-check）、
价格判定（price_value）、金额判定（money_amount TS 核）、
员工/任务预算存储与 Paperclip 判定（ai/budget）、
BillingEngine 定价（economy TS 核）、CLI 成本聚合
（cost-cli TS 核）、成本异常分档（cost-anomaly TS 核）。

## 核查结论（真缺陷，探针实证）

- 双子判定不一致：src/cost 未知（打错字）政策
  `apply_budget_policy` 回 True 放行，sre 双子回 False；
  未知政策状态两边都报 `current_cost 0.0`，花了多少
  都读 0。
- 记录形状无判定（src/cost）/判定不全（sre）：bool
  token 计 1、1.9 截断、字符串 token 崩、list model
  崩 by_model、10**400 token OverflowError、垃圾
  timestamp 落盘；构造后改成负 token，sre 合计被扣成
  负数（-3.0）可把超限拉回限内。
- 未知 provider 在 src/cost by_model 读 `cost_usd 0.0`
  冒充免费（合计虽排除，明细读免费），且无完整性标。
- 政策形状垃圾照收：list name/space_id、字符串
  provider（status 崩 `.value`）、yearly period、
  字符串 max_tokens；evaluate 字符串 cost 照判、
  NaN cost 崩引擎、NaN total_cost 崩 status。
- 政策 dict 里垃圾对象、不可哈希政策名，两边都崩。

## 修复

新唯一形状权威 `src/common/cost_value.py`（token 界复用
`limit_value` 1e12、金额复用 `money_amount`、标签复用
`usage_value`，不建第二份判定）：记录/政策构造与
track/estimate/status 时同走判定（构造后篡改不绕过），
provider 字符串规范化成枚举、未知 provider 保留标签
读未知价（`cost_usd None` + `cost_complete False`，
绝不报 0），period 词表 daily/weekly/monthly，
max_cost/max_tokens/space/name 规范化落值。未知/垃圾
政策两边统一 fail-closed（apply False、status
no_policy/unknown/invalid_policy 且 current_cost 如实
报合计或 None），垃圾 cost 判定回 False 不崩引擎，
篡改 NaN/Inf total 读 invalid 不崩不放行。

登记残留：双 CostManager 本体仍是两份实现（价格表与
政策语义不同，合并是替换批，未在本批冒充清零）；
内存记录列表无上限（进程内管理器，落盘账本另有界）；
存量已构造坏对象读面跳过/fail-closed 不回写。

## 验证

新测 `tests/test_cost_check_20261226.py` 先红 6 后绿 6；
回归 sre pricing + cap-sweep + by-model +
paperclip cost-manager 12 passed。主机高载
--noconftest 轻测，终态以 CI 为准。

未验：CI 终态、全量 conftest、常驻旧树未含修复、真模型。
