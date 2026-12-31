# REMINDER-CHECK-H 2026-12-28（提醒核查续批 h）

范围：提醒残留写面/读面新形状；a 网关/store、b reminder-time、
c reminders-cli、d settings verdict/input、f exact/secret/unbounded、
g shadow/invisible/consistency 已判定面未重做。探针只临时目录
先实证全中。判定归唯一权威 `src/common/reminder_value.py`
（身份第二拼写委托 grant 权威），不另立副本。
24 家嘲讽按 Hughes 令一直开到他们嘲我们变态真狠；本批还账点：
影子身份够不着取消、空标题/9999 提醒照落盘、影子 delivered
封口后 has_delivered 够不着。

## 真缺陷与修复

1. **身份第二拼写**：`agent:alice`/`human/alice`/`alice:ads`/
   `alice::$DATA`/`%61lice`/`CON`/边缘标点/双点/穿越/保留名
   照作 reminder/user/Space 身份与裸名并存，全角与大小写
   Space 重复两份。现委托 grant 权威 + 边缘/保留判定，全角
   折叠同一身份，Space 名单大小写去重；email/café/
   `__digest__` 保留。
2. **create/rearm 不一致落盘**：空标题、weekly 无 weekday、
   daily 无时刻、bogus repeat、run_at 9999/1999、垃圾 now
   照落盘（读面读 once/空时刻的假提醒）；rearm 容器标题
   崩 sqlite 绑定、secret 标题/9999/垃圾时刻原样写。现
   `judged_reminder_spec` 写面判定，create 中性 ValueError、
   rearm 拒绝不写。
3. **stamp/error 写面**：set_error secret 原样落盘、容器崩；
   set_run_at/mark_fired 9999/垃圾时刻原样写。现判定后写，
   垃圾不写，secret 错误读空；list 影子状态读真词。
4. **投递写面**：影子 `delivered` 状态、secret 通道/错误、
   inf 迟到、垃圾 occurrence/now 照落盘，has_delivered
   够不着影子行。现整份判定拒绝（status 须规范词），
   通道白名单键、detail secret 丢弃、-0.0 归一；
   snooze:/digest: occurrence 生产者形状保留。
5. **dispatch 写面**：影子 delivered 封口、secret 键/垃圾
   owner/时刻照落标记。现键逐段判定重建，close 只认规范
   delivered/failed，垃圾 claim 读 duplicate fail-closed
   不落标记，存量影子状态/attempts 读面判定。
6. **投递读面/settings**：存量行影子状态、secret 通道/错误、
   inf 迟到、垃圾时刻原样回吐；settings 任意键/secret 值
   照写照读。现 `clean_reminder_delivery` 白名单清洗，
   occurrence_status/distinct_users/状态计数规范化，
   settings 白名单键 + 判定值 + 规范时刻。

## 验证

守卫 `tests/test_reminder_check_h_20261228.py` 先红 6 后绿 6；
窄回归 reminder a/b/c/d/f/g/h 38 passed（`--noconftest`
高载标注，终态以 CI 为准；a 批 fixture occurrence 改生产者
ISO 形状，不降断言）；tasks/test_reminders + lead 30 passed
1 skipped，7 failed 与基线同红（scheduler job_name/tool_id
环境面，基线树复跑同 7 红，非本批回归）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

## 残留/部署注意

存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：命名空间/ADS/编码身份、
空标题/不一致 spec、影子投递/dispatch 状态今后拒绝。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号/真通知通道。
