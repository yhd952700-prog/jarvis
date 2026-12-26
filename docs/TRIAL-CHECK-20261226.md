# TRIAL-CHECK 2026-12-26（试跑核查）

范围：试跑区本体 `src/ai/trial_zone.py`（隔离运行/报告/放行转正式）。
probation 试用期闸门（probation-check-b）、审批流本体、花费估算
`budget._cost_for_usage` 既有权威未重做。

新唯一形状权威 `src/common/trial_value.py`（bot/approver/reason 委托
probation_value、approval id 委托 approval_value）。

## 真缺陷与修复（探针先实证）

1. **`decide_promotion(approved="false")` 被 bool() 读成批准**：真批准、
   Bot 写进正式员工库转正。现只认真 bool，垃圾形状
   `invalid_decision_shape`，不调 workflow、条目留 pending；
   approver/reason 同走判定。
2. **重复放行申请**：pending 中、甚至已 promoted 后可再次
   `request_promotion`，重复提交审批并覆盖 approval_id。现
   pending/promoted/rejected 三态各有明确拒绝原因，不再提交。
3. **目录键碰撞**：`_safe_key("a/b") == _safe_key("a-b")`，两 Bot
   共用同一试跑目录/报告。现安全键不变（存量目录不孤儿），有损键
   带原文哈希后缀。
4. **形状垃圾崩/骑行**：list bot_key 崩 run_trial；routine/output/
   error/usage 回显无界进 report.json。现 bot/routine 判定拒绝，
   output 封顶 20000、error 2000、usage 只留已知字段。
5. **存量报告改向**：`_save_report` 认报告文件里的 run_id，篡改
   即可写到别的 run 目录；get_report 原样读回垃圾状态。现保存只认
   调用方寻址 run_id，读面身份必须与寻址 bot/run 一致（不一致读
   缺失），status/promotion 词表封闭，pending 无合法 approval_id
   读 none。

## 登记残留

- 存量碰撞目录（旧 `_safe_key` 下 a/b 与 a-b 同目录）不自动拆分，
  读面身份不一致读缺失；拆分属数据处置，待需要时另批。
- rejected 后同 run 不可再申请（新试跑新 run 再申请）。
- 执行器本身仍是调用方代码，隔离靠上下文句柄口径不变。

守卫：`tests/test_trial_check_guards.py`。
