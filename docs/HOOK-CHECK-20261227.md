# 钩子核查 2026-12-27

范围：钩子残留面——teach 纠错 hook、死信 hook 注册/触发
（调度器+监督器）、host-command 审批 audit_hook、桌面
record_hook/audit_sink/approver。callback-check-b（合规/
限流监听器、管线 hooks/builder、Trello 回叫）与
webhook-check-b（投递/渠道 body/例程）已判定面未重做。
探针只临时目录先实证全中。判定扩唯一权威
`src/common/callback_value.py`（hook_or_none/hook_or_raise/
copy_for_hook；observability hook_or_none 改委托同一权威，
删副本判定）。

## 真缺陷与修复

1. **垃圾 hook 照收、触发时才崩/静默不触发**：
   register_correction_hook 收字符串并覆盖活 hook，
   ApprovalInterface audit_hook、DesktopController 三
   hook 收垃圾照存；falsy callable 被 `if hook:` 真值
   判定漏掉永不触发。现注册期 hook_or_raise 拒绝
   （垃圾不替换活 hook），触发期 hook_or_none 判定
   （篡改读未接线、falsy callable 照触发）。
2. **hook 改写本体**：纠错 hook 改草案 steps 注
   api_key、审计 sink 改已存审计条目 ok/params、
   approver 改将执行的 params、死信 hook 改 info
   污染后继 hook。现每 hook 拿 copy_for_hook 深拷贝。
3. **死信表篡改崩触发、重复放大**：`_dead_letter_hooks`
   篡改成 str/None 时注册 append 裸崩、触发 list(None)
   崩死信路径；同一 hook 注册 5 次触发 5 次。现注册
   篡改表读空、注册后 judged_callbacks 归一去重封顶；
   触发统一出口 fire_dead_letter_hooks（调度器两处+
   监督器一处改走它）：快照判定、垃圾条目不触发、
   每 hook 副本、异常只记类型名不回滚死信。
4. **record hook 异常翻已完成动作**：桌面动作已执行
   并落审计，record hook 抛错却冒泡成调用方错误
   （重试会重复执行动作）。现 _emit 吞 hook 异常只
   记类型名；纠错 hook 日志同口径去 exc_info。
5. **审批审计篡改静默跳过**：_audit_hook 篡改成垃圾
   后审计照崩/跳过。现篡改读 fail-closed 抛
   HostApprovalPersistError，hook 异常链不再带原文。

## 验证

守卫 `tests/test_hook_check_guards.py` 先红 5 后绿 5。
窄回归与 ruff 见 journal（`--noconftest` 高载标注，
终态以 CI 为准）。

存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。

如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号/真桌面动作。
