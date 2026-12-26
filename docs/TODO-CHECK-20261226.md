# 待办核查 2026-12-26

范围：待办草稿库（`src/integrations/task_drafts.py`）的
入账去重、列表、状态迁移、对外形状，及网关 Gmail/WhatsApp
草稿列表/同步面。草稿文本判定归 draft-check，本批不重做；
确认 CAS 赢家建任务、来源/账号中性 404 已查安全未重做。

## 真缺陷与修复

1. **重复同步重复建草稿**：Gmail 同步不标已读，同一封
   邮件每次同步都新建一条待办草稿，逐条确认即重复建
   任务；WhatsApp 重投同理只靠投递去重。现 `create` 对
   非空 `external_ref` 按来源+引用+账号去重（任何状态，
   已驳回不复活），`BEGIN IMMEDIATE` 跨 store 实例串行
   化 check+insert；回已有行带 `_created=False`，Gmail
   同步只计真新建。空引用仍各建各的。
2. **列表空可见集崩、无界、坏状态静默读空**：`account_ids=[]`
   拼出 `IN ()` SQL 直接崩；非字符串账号绑参崩；账号
   超 sqlite 变量上限崩；列表无 LIMIT 全表回；status
   非法值静默读空表像没草稿（draft-check 登记残留）。
   现空集回空、非字符串过滤、400 一块分块绑参合并排序、
   `clamp_limit` 默认 200 上限 1000、坏状态抛 ValueError，
   网关两列表面转 422。
3. **坏 draft_id 崩**：list/None/数字/bytes/超长 id 进
   sqlite 绑参 ProgrammingError。现 get/confirm/dismiss
   回 None、revert 回 False，与不存在同口径不暴露。
4. **存量垃圾状态卡死**：status 不是三状态之一的行确认
   不了也驳回不了，永远卡列表。现确认仍绝不放行，驳回
   可清垃圾状态行（CAS 带原状态守卫）。
5. **对外形状坏类型出门**：存量 blob/数字/list 字段原样
   进 `draft_out`，bytes 直接崩网关 JSON。现非字符串
   文本读空、非有限数 `created_at` 读 None，不编造。

## 验证

新测 `tests/test_todo_check_20261226.py` 先红 6 后绿 6；
回归 draft-check + guard-check 同跑。全部 `--noconftest`
（主机高载如实标注，终态以 CI 为准）。
证据 JOURNAL-todo-check-20261226.md。

## 登记残留

- 存量已重复建的草稿行不自动合并删除（删数据待 Hughes
  批）；新入账起不再新增重复。
- 草稿无到期/优先级/排序字段，属产品口径未动。
- CI 终态、常驻旧树未含修复、Hughes 视觉验收未验。
