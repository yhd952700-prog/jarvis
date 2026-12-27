# REMINDER-CHECK 20261227

提醒核查（creation/scheduling/due/fire/snooze/cancel/list、存量坏行、
gateway 写面经服务层）。20261226 首批被执行风险挡未审，本批首审；
queue-check c 提醒幂等键已判定面未重做，其残留
`reminders int(version)` 存量行面在本批。

判定唯一权威 `src/common/reminder_value.py`（委托 queue_value /
dispatch_value，不另立副本）。存量坏行只清洗读面，不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮）。

## 真缺陷与修复（探针先实证）

1. **存量坏行拖垮整表**：version/lead 垃圾、hour=99、run_at 垃圾
   让 list/describe/_next_run_at/update 全崩。现 store.get 读面
   清洗（clean_reminder_record），坏字段读中性值（version 读 0
   永不匹配真 payload、run_at 读空、human_time 明示读不出来），
   describe/_human_time/_next_run_at 同口径，一行坏不拖垮整表。
2. **容器输入 repr/崩**：create 容器 title/run_at 崩 AttributeError、
   lead inf/容器崩、bool 读 1 分钟、十万字标题无界；update 容器
   title 把 `{'api_key': ...}` repr 当标题落盘；store.create 容器
   space_id repr 落盘成 Space 身份。现全判定：容器中性 ValueError
   零回吐、标题封顶 500、space 垃圾读 None。
3. **假 snooze 重响**：handle_fire `snooze="false"` 真值 + version=True
   冒充 v1，让已完成一次性提醒重新投递；非 dict payload 崩。
   现旗标只认真 True、版本只认真整数、非 dict 中性 skipped；
   handle_dead_letter/handle_digest 同口径。
4. **snooze ack 后崩丢账**：minutes=inf/10^12 在 ack_delivery
   标记 snoozed 之后才 OverflowError，账已丢、永不重排。现分钟
   先判定（[1, 7天] 真整数/数字文本）再 ack，垃圾 error 零副作用。
5. **裸串逐字拆**：mark_digested("12") 把投递 1、2 都标记已摘要。
   现只认真整数名单，裸串零标记；space_ids 裸串读单个 Space。
6. **id 冒充/崩**：done delivery_id=True/1.9 命中投递 1；
   store.get 容器 id 崩 ProgrammingError；ack 容器状态崩；
   failures limit 容器崩。现全判定 fail-closed。

## 验证

守卫 `tests/test_reminder_check_20261227.py` 7 passed；
queue-check c 回归 6 passed（`--noconftest` 高载标注，稀疏树
本地注入 resident transport，终态以 CI 为准）；ruff F,E9 净。

未验如实：CI 终态、全量 conftest、常驻旧树、真排程器触发、
Windows 真机、真账号。
