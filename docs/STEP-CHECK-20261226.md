# STEP-CHECK 2026-12-26 步骤核查

范围：workflow store 步骤本体面——`workflow_steps` 行
（begin/finish/mark/get/list）与计划 `steps_json` 容器
（create/update/get/list 的编号/状态/失败计数/备注）。
计划步骤内容判定（标题/做什么/执行人/风险词表）仍归 TS
核心 dual155 `plan.steps`，未重做；例程 plan_steps 容器
归 routine-check，任务台账步骤归台账面，未重做。

唯一权威：`src/common/step_value.py`。

## 真缺陷与修复（探针实证）

1. 计划创建面无判定：`steps="abc"`/`[1]` 崩、list 标题
   sqlite 绑参崩、60 步越过网关 50 上限落盘。现标题/目标/
   创建人/主人有界判定，步骤 1..50 dict、内容只收有界
   JSON 原生值，非法 StoreError 422。
2. 计划更新面无判定：垃圾 steps/未知 status/字符串 version/
   inf 时刻全落盘。现状态词表、步骤容器（编号唯一/状态/
   失败计数/备注判定保值）、版本真整数、时刻有限判定。
3. 存量坏 `steps_json`（`[1,2]`/`"hi"`/`{"a":1}`/坏 n/
   坏 fail_count）原样读出，网关步骤面 `int(s["n"])`/
   `s.get` 崩。现读面清洗：非 list 读空、非 dict 行丢、
   编号/状态/失败计数/备注/title/targets/reversible/
   bot_id 读安全形，不回写。`owners` 裸字符串是一个主人，
   坏容器读空集；坏 plan_id 读 None 不崩绑参。
4. `begin_step` node 无 id KeyError、list name 绑参崩、
   字符串 seq/负 attempt/list inputs 落盘。现 run/node id
   单 token、name/type 有界单行、seq/attempt 真整数有界、
   inputs 必须 dict，非法 422。
5. `finish_step` list outputs 落盘、list error 绑参崩、
   `retryable="false"` 读成可重试、存量垃圾 `started_at`
   让 finish 崩。现 outputs dict、error/error_code 有界
   文本、retryable 只认布尔、坏开始时刻 duration 读 None。
6. 坏 id 崩绑参、`mark_step_waiting` 不存在静默回 `{}`。
   现坏 id 读 None/空集同不存在口径，mark 不存在 404；
   存量行 inputs/outputs 非 dict 读 `{}`、retryable 非
   0/1 读 None、attempt/seq/时刻/错误字段清洗，list 上限
   10000。

## 验证

守卫 `tests/test_step_check_20261226.py` 先红 3 后绿 3
（`--noconftest` 主机高载如实标注，终态以 CI 为准）。

## 残留

- 存量坏行不回写清洗（删数据待 Hughes 批）。
- 计划行本体字段（title/goal/status/version 存量坏值）
  读面未清洗，写面已判定；网关比较口径不变。
- 步骤内容字段长度界与 TS 判定同批未动（容器界 20000）。
