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
