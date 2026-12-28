# MASCOT-CHECK-B 2026-12-27 吉祥物核查续批 b

范围：吉祥物残留 exact/secret/无界与一致性形状。mascot 首批/20261227
（payload/detail 密钥、presentation verdict、prune/subscribe）、
avatar-c（mascot_value exact/secret/隐形/cap/payload 预算/detail
封顶/verdict/meta）已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/mascot_value.py`。

## 真缺陷与修复

1. **变体选择符分裂身份**：FE00–FE0D、E0100–E01EF 变体选择符与
   tag 字符此前过 id/detail 判定（只判了 FE0E/FE0F），同一视觉名
   拆影子主体。现 `_is_invisible` 全范围拒绝。
2. **重复规范键静默覆盖**：payload `{"a ":1,"a":2}` 后者胜、
   嵌套同理；detail 同形覆盖。现 payload 整拒、detail 首行胜。
3. **seen_ids 无界**：5 万 id 全量返回。现结果封 10000。
4. **presentation verdict 造假**：idle 可带 waiting/blocked
   detail_keys 浮现他人详情、非协作可造 activity_badge、协作可
   缺徽标、额外键/填充 static/任意动画类照收。现 verdict 与
   staged facts 对账（detail_keys 按状态、activity 在场 iff
   collaborating、键集 exact、static 无填充、动画类
   `mascot-anim-` 前缀、reduced 恒 `mascot-static`）；适配层传
   collaborating 事实。avatar-c 旧 fixture 同步真形状。
5. **import_state 一致性**：重复规范 agent/scope/task 后者覆盖
   （blocked 被 idle 降级）、next_seq 低于 last_seq 致序号重用、
   evil 映射/列表钩子造形、agents/scopes/tasks 无界物化。
   现 exact 容器、首行胜、上限 20000/1000/1000、next_seq 抬到
   高水位之上；export 同口径首行胜。快照 blocked/waiting 的
   detail seq 超高水位/垃圾 run/session 不再骑行。
6. **快照篡改藏日志**：重复键 JSON last-wins + 伪造 max_seq
   使恢复跳过全部日志、锁定态读 idle 假状态。现严格 JSON
   （重复键/NaN/Infinity 整拒，payload 同口径），snapshot
   max_seq 须与 state next_seq-1 及 agent 高水位对账，不符
   弃快照重放日志。恢复行流式迭代不 fetchall。
7. **record 非规范落盘**：判定过的 agent/type 仍以原填充值
   入库。现只写判定 canonical 值。compact recent_ids 有界
   取最近去重窗。

## 验证

守卫 `tests/test_mascot_check_b_20261227.py` 先红 8 后绿 8；
窄回归 mascot 首批/20261227 + avatar-c + mascot-persist
29 passed、avatar-state-engine 80 passed（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除
（avatar-c fixture 同步新契约）。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
