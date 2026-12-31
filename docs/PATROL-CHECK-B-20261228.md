# PATROL-CHECK-B 20261228

巡检残留面（bot_patrol 主轮；content-patrol 首批、watchdog-c estop 已判定未重做）。
判定仍归唯一权威 `src/common/monitor_value.py`，不另立副本。

## 真缺陷与修复（探针先实证）
1. **通知失败拖垮拉起**：anomaly_notifier 抛错时停摆 Bot 不拉起、记 error；
   restart notifier 抛错时已拉起却报 error/restarted=0；goal notifier 同理。
   现 `_notify_best_effort` 全面 best-effort（模块契约本就如此），拉起与报告如实。
2. **tried_reports 无界**：5000 条 stuck 上报一轮发 5000 次异常通报、巨文本照进摘要。
   现 `judged_tried_reports` exact list/dict、封顶 100 条、每条 tried 封顶 20 项文本有界。
3. **影子 bot_id 双拉**：`b1` 与全角 `ｂ1` 两泵同轮各拉一次、报告两行同 id。
   现 `patrol_id` NFKC 一身份，`judged_pump_items` 影子去重一主体。
4. **evil pumps dict 崩整轮**：dict 子类 items 钩子抛错拖垮整轮巡检。
   现 exact dict 才过，钩子不跑，垃圾读空轮。

## 验证
守卫 `tests/test_patrol_check_b_20261228.py` 先红 6 后绿 6 passed；
窄回归 patrol 两批+dual bot/content patrol+watchdog-c 29 passed，
monitor 三批 22 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真泵/真通报。
