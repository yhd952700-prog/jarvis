# 自批核查 2026-12-26

候选来源：approval-check-b 只读抽查——`ApprovalWorkflow` 本身不查
approver==requester，调用方是否强制未核实。

## 核查结论

- 生产 requester 只有 bot：`ProbationGate._submit_approval`
  （requester=bot_key）、`TrialZone.request_promotion`
  （requester=bot_key）。approver 来源：gate-approvals HTTP 面
  viewer principal（或 standalone "owner"），经 `_writable`
  归属/Space owner-admin 判定；trial decide_promotion 无 HTTP
  调用方（仅测试）。
- 但唯一权威 `ApprovalWorkflow._decide` 此前不查自批、空
  approver 也放行：approver 与 requester 同名（或空串）即可
  决定自己的单，approve/reject 皆然，自驳还会推进试用期计数。
  host_command 面早已有 no-self-approval（P0 F2），ai_gate 面漏。
- 其他面已查不改：workflow 审批 approvers 名单为权威、空名单
  owner fallback 自批是既有设计（owner-recheck 测钉住）；
  skill 审批 HTTP 面 require_admin_principal，Boss 批自己发起
  的运行是既有口径。

## 修复

`ApprovalWorkflow._decider_allowed`（唯一权威，三路汇入同门）：
空 approver 拒；approver 与 requester 归一
（normalize_principal，human: 前缀/空白同体）后大小写不敏感
同名拒，approve/reject 皆拒、留 pending 可重试、审计
best-effort 留痕（self_approval_refused），审计失败不放行。
人类主体 human/hughes/owner 同名例外，与 host_command
`_HUMAN_PRINCIPALS` 先例一致（bot 恰叫 owner 时机主仍可决）。

配套：`tests/test_approval_reasoning.py` pending fixture 原用
同名自批（非其意图）改 approver="boss"。

## 验证

- 新测 `tests/test_self_approve_check_20261226.py` 先红 3
  （自批/自驳/空 approver）后绿 4（含人类同名例外）。
- 回归 approval-reasoning + probation-trial + b06-space：
  33 passed，2 failed 为 --noconftest 缺 AUDIT_DB_PATH 环境面
  （conftest 重定向，既有面，与本批无关）。主机高载
  --noconftest 轻测，终态以 CI 为准。

未验：真模型任务、CI 终态、常驻旧树未含修复。
