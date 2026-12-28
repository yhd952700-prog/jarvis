# TICK-CHECK 2026-12-27（滴答核查）

范围：tick 残留面——LocalScheduler._tick（shedding 信号/
延期计数/claim 行/计数器与并发槽）+ 审计链 checkpointer
tick/record_*/snapshot/构造形状。cron-c TickTrigger verdict、
scheduler a/b 工作流 tick 与 job 行、checkpoint 首批构造/
假绿已判定面未重做，探针只临时目录先实证全中。判定扩
唯一权威 `src/common/scheduler_value.py`（tick_flag/
tick_counter/tick_slots/claimed_job_rows）与
`src/common/checkpoint_value.py`（clean_tick_dict/
failures_present/checkpoint_id_present/tick_error_label/
clean_tick_counter/clean_last_error/clean_status_counts，
secret 清洗委托 log_value）。

## 真缺陷与修复

1. **假 shedding**：信号返回 `"false"` bool() 读真，非关键
   作业被无限延期；容器延期计数 `+=` 崩 tick（on_error
   停整个排程器）。现信号只认真 True，延期/累计计数 exact
   有界判定，垃圾读 0 不崩。
2. **垃圾 claim 照执行**：claim 返回裸串 `"abc"` 逐字拆成
   三个 job 执行，dict/int/None 崩或误读。现只认 exact
   list/tuple 里的 exact dict 行、封顶空槽数，垃圾零执行。
3. **篡改计数器/上限/active 崩 tick**：`_ticks` 容器、
   cap 容器、`_active` 裸串全崩。现计数器判定重置、垃圾
   cap/active 读无空槽（不超领、不崩）。
4. **checkpointer secret 骑行**：coverage/result 容器
   `api_key` 原样进 snapshot 与 tick 输出，failures repr
   进 last_error，容器 new_checkpoint_id 照计已写。现
   输出/快照清洗（secret 键丢弃），失败只记中性文案，
   checkpoint id 只认 exact 正 int/有界文本。
5. **record_error 崩/回吐**：evil 异常 `__str__` 崩
   record_error（违 tick 永不抛进宿主），异常原文无界
   回吐。现只记异常类型名。
6. **非 dict rolling/coverage 半记录**：rolling 非 dict
   在日志 `.get` 崩、ticks 不计数；coverage 非 dict 先记
   degraded 再崩改 failed 双计数。现全判定：非 dict
   rolling 读 failed、非 dict coverage 读 degraded，
   单状态计数、ticks 照计。
7. **构造回吐/假工厂**：segment/rolling/daemon 垃圾 repr
   （含 secret）进 ValueError，非 callable store_factory
   照收每 tick 假 failed，rolling_max_age 原样存。现中性
   报错零回吐、工厂 callable 构造拒绝、存判定值；tick
   内篡改 segment/every/max_age/interval 同判定回落默认。
8. **failures 假值串**：rolling `failures="false"` 读失败。
   现假值串/空不造失败，真失败串/非空列表照计（旧
   `failures="x"` 口径保留）。

## 验证

- 守卫 `tests/test_tick_check_guard.py` 先红 7 后绿 7。
- 窄回归守卫+checkpoint 首批+scheduler a/b+cron-c
  **31 passed**（`--noconftest` 高载标注，终态以 CI 为准）。
- ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号/真审计链长跑。
