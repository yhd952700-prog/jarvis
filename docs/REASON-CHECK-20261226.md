# 理由核查 2026-12-26

候选来源：reject-check 只读抽查——驳回理由可为空、无必填门；
gateway/ai 其他驳回面未审。本线核决定理由本身的校验面。

## 核查结论

- 理由为空是既有口径（policy 面明写「拒绝理由（可留空，
  记入审计）」），不设必填门，不改。
- 网关面理由已 cap：gate_approvals / approvals / plans
  max_length=1000，policy/employees_ext 等 500。
- 真缺陷：唯一权威 `ApprovalWorkflow._decide` 对 reason
  零校验。内部面 probation/trial_zone 直调无 cap 无类型
  校验——非字符串（list/None/int）原样进审计 details 与
  台账 comment（sqlite 绑定 list 崩、决定回滚），超长
  理由无界进审计链与台账，纯空白理由原样存、审计与
  展示不一致。

## 修复

新唯一权威 `src/common/reason_value.py`
（`decision_reason_or_none`，cap 与网关面同为 1000）：
非字符串或去空白后超长读 None，`_decide` 拒绝决定、
留 pending 可重试，不静默截断人类证据；合法理由去
空白，审计与台账存同一份；纯空白存 ""。

## 验证

新测 `tests/test_reason_check_20261226.py` 先红 4 后绿
（见 JOURNAL-reason-check-20261226.md）。主机高载
--noconftest 轻测，终态以 CI 为准。

未验：CI 终态、常驻旧树未含修复、真模型。
