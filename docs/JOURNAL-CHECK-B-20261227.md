# JOURNAL-CHECK-B 2026-12-27 日志本核查续批

范围：journal 残留面——`ExecutionJournal` 构造/垃圾身份读面/
检查点对象与归属/完成集哈希/存量 JSON 解析/产物路径/恢复
扫描年龄锚点、任务 journal 单例、`log_field_text`、
`derive_state`。journal-check（写面/存量行/检查点参数/
bootstrap/结构化/保留）与 log-check a/b（formatter/轮转/
scrub）已判定面未重做，探针只临时目录先实证全中。判定扩
唯一权威 `src/common/journal_value.py`，secret 键/文本委托
redaction，严格 JSON 委托 atomic_value。

## 真缺陷与修复

1. **空路径假耐久**：`ExecutionJournal("")` 静默开临时库，
   记录照收、进程一退全丢；None/容器/目录裸崩。现路径 exact
   判定（str/Path、非空有界、目录拒绝），`:memory:` 保留。
2. **垃圾 execution_id 读面裸崩**：completed/failed/
   artifacts/latest_checkpoint 容器绑参 ProgrammingError。
   现读面中性空/None，verify/record_completion 中性
   ValueError，interval 容器 secret 不再回吐进错误。
3. **检查点对象/归属未判定**：垃圾 checkpoint 对象
   AttributeError 崩；他 execution 的检查点只要重放形状
   相同照过；水位 past 重放照过。现 exact
   JournalCheckpoint + 归属一致 + 水位不越 max seq，
   否则 CheckpointCorruptError fail-closed。
4. **完成集哈希碰撞**：裸串逐字拆、`{"a\nb"}` 与
   `{"a","b"}` 同哈希、容器/None 裸崩。现名字全判定去重
   封顶，垃圾 ValueError，合法集哈希格式不变。
5. **secret 键明文落账本**：payload/result 的
   api_key/password/token 键原样落盘并骑行读面。现
   payload 判定 exact 类型（evil 子类钩子不跑）且
   secret 键全深度丢弃，存量行读面同清洗。
6. **存量重复键翻转**：payload/result 重复键 last-wins
   翻 artifact_path/结果，产物路径无界/换行照骑行。现
   严格 JSON（重复键/NaN 拒绝）+ 1MiB 解析封顶，产物
   路径单行有界判定。
7. **恢复年龄锚错**：age 从首次 start 算，刚重启的
   execution 被 older_than 过滤误报孤儿（实证 2020 首启
   + 刚重启照报）。现锚最新 start，未来 ts 年龄读未知。
8. **单例垃圾/已关闭复用**：`_get` 容器 unhashable 崩、
   空路径临时库、已关闭 journal 照发（execute 崩 None）。
   现路径判定、关闭即重建、缓存封顶。
9. **log_field_text evil/secret**：evil `__str__` 崩 emit、
   secret 形态文本照落。现 exact str/数/bool、其余读空，
   文本经 redaction 脱敏。`derive_state` 垃圾迭代读空态，
   stages 封顶。

## 验证

守卫 tests/test_journal_check_b_20261227.py 先红 9 后绿 9；
窄回归守卫+journal 前批+execution journal/recovery/
locking/defect-e+data-root+structured+log a/b **76 passed**，
runner checkpoint **14 passed**（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）；events/executions 全量
replay 无界为既有局限（append-only 真源，截断会丢恢复
依据）未动。

如实未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号。
