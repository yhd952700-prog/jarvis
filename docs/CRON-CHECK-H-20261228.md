# CRON-CHECK-H 2026-12-28

定时残留新形状；cron 首批/b/c/d/e/f、schedule、scheduler、routine a/b/c 已判定面未重做。探针只临时目录先实证。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. facade 裁定不一致：missed 垃圾/影子 decision 照骑（调用方非 skip 即执行）、execution_window `in_window="false"` 经 bool() 读 True、classify 原样回吐、preset 垃圾 cron 照骑。现判定归唯一权威 `src/common/cron_value.py`（judged_missed_decision / judged_execution_window / judged_classify_schedule / judged_preset_cron），exact 形状+一致性，fail-closed。
2. next_uneven 过去/等于 now 的 next_ms 照接受（推进倒退重触发）、uneven 旗标与 next 不一致照骑。现须 next > max(anchor, now) 且旗标一致。
3. 存量 schedule/timezone/window 原样骑读面（secret/巨串/路径/垃圾、影子空白第二拼写）。现读面规范判定或读空（window 判定归 routine_value.window_or_none），存量行不回写不删。
4. 不可见/编码文本：PUA/未分配/填充字照进表达式，标点/实体/百分拆分 secret 绕本地脱敏。现拒绝，secret 形委托 distill 唯一权威。
5. tick 影子/额外 staged facts 照被无视；极小间隔（<1us）timedelta 舍成 0 忙循环。现影子/额外事实拒绝，TS+Python 双面极小间隔 raise_value。

## 验证
守卫 tests/test_cron_check_h_residual.py 先红 6 后绿 6；窄回归 cron b–h+routine-c 42 passed、tick 双引擎 11 passed、dual routines schedule 6 passed / 4 红（tools venv 缺 croniter 既有基线）；--noconftest 高载标注，终态以 CI 为准；ruff F,E9 净；tests 零删除（b/e 假裁定形状配套改真实形）。

## 残留/部署
存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：垃圾 decision/window/classify/preset 裁定今后 fail-closed，next_uneven 须未来时刻，tick 间隔须 >=1us。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
