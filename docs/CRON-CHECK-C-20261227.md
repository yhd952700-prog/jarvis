# CRON-CHECK-C 2026-12-27（定时核查续批 c）

范围：TickTrigger verdict 回填 + 构造/status 形状残留面；
cron 首批（cron_value 写面/tick/enqueue）、b 批
（routines.schedule 信封）、natural/scheduler 已判定面未重做。
TS tick-trigger 核心仍是判定权威，判定扩唯一权威
`src/common/cron_value.py`（`judged_tick_verdict` exact 形状 +
staged facts 精确对账），探针只临时目录先实证全中。

## 真缺陷与修复

1. **篡改 interval verdict 照收**：负数/inf/999/bogus action/
   容器 interval/额外 secret 键全照构造。现 verdict 与 staged
   数值事实精确对账，垃圾中性 RuntimeError fail-closed。
2. **间隔输入 secret 回吐**：容器 interval repr 进 ValueError；
   evil 子类 float 钩子。现 exact int/float/bool/有界 str 判定，
   错误零回吐；callback/on_error 非 callable 构造拒绝。
3. **假 running**：`running="false"` bool() 读 True。现 exact
   bool 对账。
4. **shutdown 垃圾 plan 丢调度器**：bogus action 把 scheduler
   置 None 却不 shutdown（泄漏+假停）。现 plan 对账，垃圾
   拒绝且调度器保留。
5. **job_error 篡改吞真错误**：ignore_cancelled 对非取消错误
   照吞；report 对 None 照报 on_error(None)。现与
   truthy/is_cancelled 事实对账。
6. **status 篡改骑行**：engine/version 容器 secret、running
   假值串、interval NaN、job_count 999、next_run_index
   -1 回绕/999 崩。现全对账（engine 固定、计数=事实、
   index=末 tick job），version/iso exact 有界文本，jobs
   封顶 10000，job id exact 文本。
7. **start_plan 垃圾照启动**：已启动时 bogus plan 继续走
   APScheduler 构造。现 plan exact 对账（job_defaults/
   replace_existing/next_run 常量），垃圾拒绝不替换调度器；
   version 只认 exact 有界文本，不再 str() 化。

## 验证

- 守卫 `tests/test_cron_check_c_guard.py` 先红 6 后绿 6。
- 窄回归守卫+cron 首批/b+tick-trigger+natural
  **23 passed / 4 红**为 venv 缺 croniter 既有环境
  （`--noconftest` 高载标注，终态以 CI 为准）；真 TS
  tick-trigger 套在内通过。
- ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真 APScheduler 长跑、真账号。
