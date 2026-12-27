# 预算核查续批 2026-12-27

范围：预算残留面——员工/任务预算身份形状、存量坏身份行、
迁键回填/回滚、花费总览、容量预算形状（上批
context_budget/capacity_budget 残留中的 capacity）。
已查安全未重做：首批 budget-check-20261226 的
policy/放行/任务策略判定、Paperclip 阈值引擎、
context_budget TS 判定适配面、用量账本/双 CostManager。

## 核查结论（真缺陷，探针实证）

- 身份容器骑行：agent_id/space_id 容器经 str() 把
  repr（含 secret）进视图与落盘键，delete 按 repr 键
  删；record_goal_usage 容器名 repr 落盘；
  set_task_budget 容器 employee 原样存并回吐；
  _clean_name 经 clean_required_name 同样 str() 化。
- 存量坏行整表崩：spend_gate_summary 遇重名/容器
  agent_id 抛错整表不可用，错误回吐 secret；
  _normalise_usage last_source/updated_at 容器 repr。
- 迁键覆盖丢数据：backfill 两条记录同目标 agent_id
  双双计划迁移，后者覆盖前者（updated=2 实剩 1 条）；
  bots 裸串逐字拆、rollback 容器裸 TypeError。
- 容量形状崩：assess_capacity budgets/usage 非 dict
  AttributeError，tuple 指标键 repr 进拒绝文案，
  混合类型 breach 键 sorted() 崩。

## 修复

判定扩唯一权威 `src/common/budget_value.py`
（`id_or_none`/`text_or_empty`，阈值判定仍归
Paperclip/TS 核）：写面身份垃圾 BudgetError 零写入，
存量身份垃圾读空不回吐；总览单行歧义跳过（硬闸仍
fail-closed）；回填计划目标去重、碰撞计数跳过绝不
覆盖，bots/employees 只认列表，rollback 路径判定；
capacity 指标名判定文本、拒绝不回吐原键。

## 验证

守卫先红 5 后绿 5；回归 budget-20261226 +
capacity + budget-value 11 passed（--noconftest
高载标注，终态以 CI 为准）；ruff F,E9 净。

## 残留

存量坏行只清洗读面不回写（Hughes 已批删坏行，须
备份+清单+CI 绿轮，本线未删数据）。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、
真模型结算。
