# Strategy Matrix Policy — V1.0 Policy Baseline

Status: **V1.0 policy baseline finalized (口径定版)**. Approved by Hughes
(Owner) on 2026-12-11 20:08 PST.

Scope note: V1.0 finalizes the policy wording only. A strategy engine in complete form
that automatically classifies operations into R0–R3 and applies this
matrix on a live execution path is **not implemented in V1.0**; its
implementation is scheduled before V2.0. Nothing in V1.0 product copy,
release notes, or documentation may claim otherwise. Existing approval
gates, the ABAC policy kernel, and the emergency-stop wiring remain in
force as they are; this document does not by itself grant any new
automatic-execution path.

中文口径：V1.0 只完成策略口径定版，不宣称策略引擎已经完整实现；
策略引擎（自动分级并按矩阵自动应用的活路径）实现排在 V2.0 前。
现行审批门、ABAC 策略内核与急停接线维持原状，本文件不新增任何
自动执行通道。

## The four risk tiers / 四级基准

| Tier | English baseline | 中文口径 |
| --- | --- | --- |
| R0 | Read-only observation may execute automatically. | R0 只读观察可自动执行。 |
| R1 | Low-risk, reversible internal operations may execute automatically only within a scope the user has authorized in advance. | R1 低风险可逆内部操作仅在用户预先授权范围内自动执行。 |
| R2 | Operations with real impact must be tested first, then approved according to the authorized scope. | R2 有实际影响操作先测试再按授权范围审批。 |
| R3 | Deleting data, changing security permissions, funds operations, sending externally, and production releases require the Owner's explicit approval for the specific operation. | R3 删除数据/修改安全权限/资金操作/对外发送/生产发布须 Owner 针对具体操作明确批准。 |

## Standing rules / 补充规则

1. **Unknown risk means no automatic execution.** If the risk tier of an
   operation cannot be identified, automatic execution is prohibited by
   default. （无法识别风险等级默认禁止自动执行。）
2. **No self-escalation.** The AI may not raise its own permissions.
   （AI 不得自行提升权限。）
3. **Approval is not a standing grant.** A one-time approval does not
   constitute indefinite authorization for future operations.
   （单次批准不构成未来无限期授权。）
4. **Audit, backup, rollback.** Important operations retain audit records,
   backups, and a rollback path. （重要操作保留审计/备份/回滚。）

## Relationship to neighbouring baselines / 与相邻口径的关系

- The account data package is the JARVIS Core Data Migration Package
  （核心数据迁移包）; it is not a complete backup, and its manifest and
  exclusions follow that baseline.
- Emergency stop stops autonomous execution and tool calls while Owner
  plain-text chat may continue; its status wording (including
  「停止请求中」 while a stop is being applied) follows the emergency-stop
  baseline, not this document.
- Where this matrix and a stricter existing gate disagree, the stricter
  rule wins until the V2.0 strategy-engine implementation is reviewed.

## V2.0 implementation gate / V2.0 前实现门

Before V2.0, the strategy engine must be implemented and verified:
automatic R0–R3 classification with unknown-risk default-deny, R1 scope
enforcement against prior user authorization, R2 test-then-approve flow,
R3 per-operation Owner approval, no self-escalation, approval expiry, and
audit/backup/rollback evidence for important operations. Until that gate
passes, V1.0 wording stays at "policy baseline finalized; engine not yet
implemented".
