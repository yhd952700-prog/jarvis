# WORKFLOW-CHECK 2026-12-26 工作流核查

范围：workflow store 本体面——定义（create/update/get/list/
启停）、运行（create/get/list/节点/变量认领/durable/收尾）、
触发器（sync/due/event/list/mark）与概览 summary。
定义图判定（节点/连线/条件/触发器规范化）仍归 TS 核心
`sidecar/src/workflow-definition.ts`，未重做；步骤面归
step-check、审批面归审批核查，未重做。

唯一权威：`src/common/workflow_value.py`（原语判定委托
`src/common/step_value.py`，不建第二份）。

## 真缺陷与修复（探针实证）

1. 定义写面无判定：非 dict 定义 TypeError、list name/owner
   sqlite 绑参崩、`enabled="false"` 落盘读回启用。现定义
   必须有界严格 JSON dict，name/description/owner/creator
   有界判定，enabled 只认真 bool/0/1，非法 422。
2. 触发器垃圾崩在定义落盘之后：interval `every_seconds=
   "abc"`/巨值、daily `99:99` 让 create 先插入定义再在
   sync_triggers 崩，留半成品定义；未知触发器类型落死行。
   现触发器先判定（类型词表、interval 1..7 天真整数、
   daily HH:MM、event 名/filters 有界，与 TS 核心界一致）
   再落任何行，sync 先判定再删旧行，拒绝零写入。
3. owners 裸字符串逐字拆：`owners="alice"` 查不到 alice
   的定义/运行/概览，owner `"a"` 反而可见；list owner
   绑参崩；visible_space_ids 裸字符串同病。现裸字符串是
   一个 owner/Space，坏形状读空 fail-closed。
4. 运行写面无判定：list inputs 崩、list trigger_payload/
   owner/space 落盘或绑参崩、未知 trigger_type、字符串
   def_version int() 崩、durable_state 任意词。现逐字段
   判定拒绝，space 不再 str() 化成 repr 身份。
5. 变量面：update_run_variables list 原样落盘、claim
   list key 崩 unhashable、list claim value 落盘、release
   list token 形状未判。现 variables/claim 必须 dict、
   key 有界标签、release 坏形状读 False。
6. 收尾面：finish outcome/error list 绑参崩、finish 到
   pending 可复活、不存在的 run 静默回 `{}`。现只收
   终态、文本有界判定、不存在 404。
7. 存量坏行：`enabled='false'` 让 get/list 定义 int()
   崩、非 dict definition/inputs/variables/config JSON
   原样读出崩消费方 `.get`、垃圾 version/segment/时刻
   原样骑行、summary 把未知 status 塞进计数。现读面
   清洗不回写，summary 只计已知状态。
8. 触发器读/标记面：due now 垃圾 float() 崩、list kind
   绑参崩、存量非 dict config 崩 event/mark、
   `retire="false"` 读成退役。现坏形状读空/拒绝，
   mark 按权威重算 next_due，list 上限 10000。

## 验证

守卫 `tests/test_workflow_check_20261226.py` 先红 3 后绿 3
（`--noconftest` 主机高载如实标注，终态以 CI 为准）。

## 残留

- 存量坏行不回写清洗（删数据待 Hughes 批）；未知存量
  run status 如实读出字符串，summary 不计数。
- run 状态机迁移（终态后 mark_running 等）属引擎语义，
  本批只判形状未改迁移口径。
- variables 值仍 `_dumps` 宽容序列化（引擎输出形状），
  只判容器/键/大小。

## 续批 b（2026-12-27）引擎执行残留面

范围：`WorkflowRuntime` 构造/start_run/审批决定/取消/过期/
恢复入口、节点 config 与 bridge 回包、definition 图查询与
条件求值。store 本体（首批）、step、scheduler 已覆盖面未重做，
探针先实证。判定扩唯一权威 `src/common/workflow_value.py`
（max_steps/now/timeout/segment），engine/definition 委托。

真缺陷与修复：

1. **停用流程直跑**：`start_run(enabled="false")`/容器真值照跑
   （scheduler 只修了 tick 面）；记录非 dict AttributeError、
   缺 def_id KeyError、version 字符串 ValueError 裸崩、
   `background="false"` 真值后台跑、space 容器 str() 成 repr
   身份落盘。现记录/enabled/def_id/version/background/space
   全判定，垃圾 StoreError 中性拒绝、零建 run。
2. **构造垃圾照存**：max_steps NaN 让死循环守卫永不触发、
   字符串在 walk 崩、天文值守卫失效；store/bridge/sleep/
   durable_db_dir 垃圾照存待深处崩。现入口判定拒绝。
3. **决定/取消身份崩骑行**：approval_id 容器 sqlite
   ProgrammingError 裸崩，decided_by/comment/cancelled_by/
   reason 容器 repr 进审计与错误；expire now 字符串崩、
   NaN 静默永不过期；recovery/resume 容器 id/space repr
   进错误。现全判定中性拒绝，审批保持 pending、运行不取消。
4. **节点 config 垃圾执行**：config 非 dict 崩、instruction
   容器 repr 当指令真执行、timeout 字符串崩/天文/负数照传
   bridge、approvers 容器条目、bridge 非 dict 回包 `**` 崩。
   现 config/文本判定（垃圾指令读空不执行）、timeout 垃圾回
   默认 600 且钳 [1,86400]、approvers 只认标签、回包非 dict
   节点失败不回吐。
5. **图查询/条件崩**：definition/nodes/edges 垃圾
   AttributeError 崩运行线程，contains 不可哈希 TypeError。
   现读空/不成立 fail-closed。

验证：守卫 `tests/test_workflow_check_b_20261227.py` 先红 6
后绿 6；+首批守卫 9 passed；引擎回归 9 passed + 2 红为
`--noconftest` 缺 AUDIT_DB_PATH 既有环境，带临时 env 复跑
2 passed（高载标注，终态以 CI 为准）。

残留：存量坏行不回写（删数据待 Hughes 批）；bridge 回包
dict 内字段形状归执行层各面。未验：CI 终态、全量 conftest、
常驻旧树、真 durable/真账号。
