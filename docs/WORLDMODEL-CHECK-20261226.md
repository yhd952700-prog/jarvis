# WORLDMODEL-CHECK 2026-12-26 世界模型核查登记

世界模型残留面核查：vision/perception-check 已覆盖的感知
输入/记录形状、WorldModel 实体封顶/events 副本/last_seen
只进不退不重做。本批查感知 WorldModel 残留、因果守卫与
确定性状态沙盘（`src/intelligence/causal_world.py`，明确
`is_world_model=False`）及网关形状。判定仍归 TS 核心
（causal-world / perception judgement），本批只判形状
（新唯一权威 `src/common/worldmodel_value.py`，单行文字
委托 `policy_value`、深拷贝委托 `vision_value`）。

## 真缺陷与修复（探针先实证）
1. **假值旗标开因果门**：`confounders_declared="false"` /
   `refutation_done="false"` 真值读已声明，图读 identifiable。
   现只认真 True。treatment 与 outcome 同名（归一后）此前
   亦读 identifiable，现拒绝。
2. **节点/状态键身份无界与碰撞**：边节点十万字/换行照收、
   `" a "` 与 `"a"` 是两个节点致 treatment 查无；initial 键
   `1` 与 `"1"` str() 化碰撞合并、空键/十万字键照进
   final/trace、未知 delta 键十万字换行原样回显错误。
   现身份判定（strip、单行、≤200、非字符串拒绝不 str()
   化），未知键回显有界。边封顶 2000、状态键 200、步
   2000（此前直调无界，5000 边逐边 IPC 长时间不回）。
3. **沙盘守卫静默失效**：`nonnegative_keys="cash"` 裸串
   被 set() 逐字拆，守卫从不生效（cash 照样 -5）；未知
   守卫键（拼写错）同样静默不保护；不可哈希条目裸崩
   TypeError。现裸串是一个键、未知/垃圾守卫键拒绝。
   有限输入溢出 `inf` 此前照进 final/trace，现拒绝。
   space_id 超 128/控制字符此前冒泡 sidecar unavailable，
   现同其他坏主张读 space 拒绝。
4. **WorldModel 别名与重复**：apply 存调用方活对象，apply
   后改 entity/attributes/id 即改模型事件日志；同一观察
   重复 apply 事件/关系双记。现 apply 存重判快照、同 id
   重 apply 为 no-op。
5. **关系垃圾与伪造来源**：`{}`、list subject、数字
   predicate 原样记录；预置 `source_observation` 伪造值
   setdefault 保留。现关系行判 subject/predicate/object
   身份、来源一律盖章真观察 id、同行去重。旧 vision 测
   无形状关系行同轮配套改真形状。
6. **实体截断合并与 last_seen 时区**：超长实体截断 128
   使共享前缀的两个实体合并成一个、属性串户；mutated
   时间戳 `+08:00` 字符串词典序胜过同一 UTC 时刻。
   现身份超长读未知不截断合并，apply 快照时间 UTC 归一
   后比较，mutated state/confidence 同轮重判。

## 登记残留
- 存量坏行不回写（删数据待 Hughes 批）。
- 视觉语义无真引擎、沙盘非世界模型登记不变；情景推演
  `scenario_sim` 本体未重做（另批）。
- 同 id 观察内容不同亦读重 apply no-op（id 即身份）。

## 未验
CI 终态、全量 conftest（高载 --noconftest 如实标注）、
常驻旧树未含修复、真机摄像头/屏幕/Windows、真引擎。
