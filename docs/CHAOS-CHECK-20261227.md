# CHAOS-CHECK 20261227

范围：演练残留面——ops 单账本演练报告 record/last/count 与
backend-D 状态 facts；双引擎适配信封/verdict 回填
（simulation-check）已判定面未重做。探针只临时目录先实证。

## 真缺陷与修复（判定唯一权威 `src/common/simulation_value.py`）

1. **账本写面全失效**：`lock_or_none` 只认
   `threading.RLock`，真 RLock 类型在 `_thread`，ops 账本
   每次写事务都抛 `invalid ledger path/lock`，演练报告
   根本入不了账。现认 `_thread.RLock`，假锁仍拒。
2. **假 ready 报告 + secret 骑行**：`record_chaos_drill`
   浅拷贝照收任意 dict，`counts passed=4/total=4` 无场景
   假报告与 `api_key` 一起进账本、进状态 facts。现
   `chaos_report_or_none` 只认 `run_chaos_drill` 真发形状
   （精确键集、场景 id/label 序、counts/tier 与场景对账、
   isolated/real_data_touched 只认真 bool、evidence 判定
   且 secret 键拒），垃圾写前中性 ValueError 零写入；
   判定深拷贝，调用方事后改嵌套不毒化账本。
3. **篡改行崩 facts / 假计数**：存量行 counts 容器崩
   `_facts_chaos` 的 `int()`，`passed=999/total=-1` 照进
   facts，垃圾行膨胀 count。现读面
   `judged_chaos_history` 只留判定行（最新 20 份封顶），
   last/count/facts 只读判定行，篡改行跳过不崩不冒充。
4. 场景 id/label 唯一权威收进 `CHAOS_SCENARIOS`，
   `chaos_drill` 与判定同源，不另立副本。

存量坏行读面跳过不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据；record 时历史经判定清洗后写回，
坏行随新报告自然淘汰）。

## 验证

守卫先红 7 后绿 9 passed；窄回归守卫+simulation-check+
backend-d chaos 20 passed / 1 红为稀疏树缺 frontend 文件
既有环境；atomic 两套 11 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
