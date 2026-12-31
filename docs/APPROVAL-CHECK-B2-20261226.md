# APPROVAL-CHECK-B2 2026-12-26 审批核查续

范围：ai-gate 审批本体 `ApprovalWorkflow`（试用期/试跑放行闸门）
提交面、读/决定/回滚 id 面、Space 可见性判定、存量台账行与
legacy 表迁移。自批归 self-approve-check（owner_value），决定
理由归 reason-check，权限中心审批卡归 permission-check，
principal 归 principal-check，文本安全归 draft_value，不重做。
已查安全未重做：落盘先于内存、审计先于状态、CAS pending-only
决定、并发双决定串行、跨 Space 决定不可见、回滚补偿口径。

## 真缺陷与修复（新唯一权威 src/common/approval_value.py）

1. **提交面全无判定**：list subject/action 落内存 repr、落账
   sqlite 绑参崩；空/list/`role:admin` requester 建无主单，
   谁都能决（自批门只比同名，空 requester 不触发）；垃圾
   risk_level 原样落盘；list space_id str() 化成假 Space；
   十万字/换行 subject 骑行进审计与推送标题。现 subject
   单行 ≤500、action ≤5000、requester 严格主体、risk 词表
   LOW/MEDIUM/HIGH/CRITICAL 归一、space_id token，非法
   ValueError 拒绝、单不成立不落半行。
2. **坏 id 崩读/决定面**：list/dict id 让 get/status/approve/
   rollback 全 TypeError unhashable。现坏 id 读缺失/False，
   垃圾 space 作用域永不匹配。
3. **Space 可见性逐字拆+子串匹配**：`principals="alice"`
   拆成字符集，可达账号 "a" 的 membership；`roles="owner"`
   子串匹配，role "own" 即命中；list space_id str() 化查
   假 Space。现裸串是一个主体/一个角色、精确匹配，垃圾
   space fail-closed，legacy 空 space 口径不变。
4. **存量坏行崩启动/整单消失/无主可决**：`inf` created_at
   OverflowError 崩 `_load_persisted`；大写 status 整单被
   跳过消失；blob subject 骑行进 JSON 面；未知 risk 读
   LOW 冒充低风险；坏 requester 行谁都能决。现 status/risk
   归一（未知 risk 读 HIGH）、文本清洗、坏 id/坏 requester/
   未知 status 行跳过 fail-closed、重复 id 首条为准、时刻
   有限带宽判定（bool/inf/巨值读 now 不崩）。
5. **legacy 迁移同类**：pending 行 decided_at 被 `_epoch(None)`
   读成 now 带假决定时刻；未知 status 原样迁入后读面跳过
   且旧表已 DROP 整单丢失；blob/垃圾字段原样迁入。现同走
   判定：未知 status 读 pending 重新问人绝不读 approved，
   pending decided_at 保持 NULL，坏 id/坏 requester 不迁入。

## 验证

新测 tests/test_approval_check_b2_20261226.py 先红（权威缺失）
后绿 5；回归 approval-reasoning+self-approve+reason+
persist-refresh+sweep2+b06-space 32 passed；p0-ledger+
probation-check+s3-4-gate 32 passed + 3 环境红（tools venv
缺 requests_toolbelt，fwire venv 复跑 3 passed）；--noconftest
主机高载如实标注，终态以 CI 为准。

登记残留：存量坏行跳过读面不回写（删数据待 Hughes 批）；
host_command/desktop/workflow 三审批面不在本批；pending
列表无上限（台账行数口径既有）。

如实未验：CI 终态、全量 conftest、常驻旧树未含修复、真模型。
