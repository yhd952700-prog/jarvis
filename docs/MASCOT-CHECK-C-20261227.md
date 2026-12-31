# MASCOT-CHECK-C 2026-12-27

吉祥物残留 exact/一致性核查续批 c。判定仍归唯一权威
`src/common/mascot_value.py`（新增 `past_epoch_or_none` /
`next_seq_or_none`），engine/persistence 只消费判定。

## 真缺陷与修复（探针只临时目录先实证）

1. 未来事件时间戳（9999）照应用：completed 截止钉死、
   updated_at 未来使 prune 失效。现 apply 拒未来（300s 时钟
   偏差容差，EXPIRED）；persistence 重放行时间戳须不未来于
   store 时钟（重放时钟=行时间戳，引擎面看不见）。
2. import 未来/缺失 completed_deadline 永久钉死 completed；
   非 completed 作用域带 deadline 骑行。现坏/远未来 deadline
   读 idle、非 completed deadline 读空；import updated_at
   未来读空。内存篡改 completed 无 deadline 到期回 idle。
3. seq=MAX 后 next_seq 溢出 SQLite 范围、emit 崩、export
   读 1 序号重用风险。现 seq 判定封 MAX-1，MAX 为 next_seq
   耗尽哨兵（export/import/meta/compact/snapshot 对账全
   round-trip），耗尽 emit 明确 ValueError。
4. emit agent_id/employee_id NFD-NFC、NBSP 同身份误报
   differ；event_id str 子类 eq 钩子崩出。现规范形比较、
   event_id exact str。
5. persist 路径 NBSP/表意空格影子段照收；verdict
   static_badge/label_zh NFD/NBSP 非规范照收。现拒绝。

## 验证

守卫 `tests/test_mascot_check_c_20261227.py` 先红 5 后绿 5；
窄回归 mascot 首批/20261227/b + avatar-c/d 29 passed
（1 红为 import 到期改 updated_at，批内改读 idle 后复跑绿），
engine+persist 93 passed（`--noconftest` 高载标注，duration
core 临时接线；终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest
（稀疏树缺模块）、常驻旧树、Windows 真机、真账号。
