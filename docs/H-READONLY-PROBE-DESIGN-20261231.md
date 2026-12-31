# H 只读探针单入口设计（2026-12-31，不盲迁）

> 落地状态：connect_sqlite_readonly 已实现，迁移顺序第1类15文件+
> 第2类读写混合4文件8只读站点+第3类备份/快照11文件逐站点
> 分源只读/目标读写已迁，裸连接余4（单入口本体2+基准/演练
> 登记不迁2）。备份目标新增 connect_sqlite_backup_target：
> 不切 journal（活 WAL 目标切 journal 实测 locked 失败，
> backup API 本就以源覆盖含 journal 模式），只设 busy_timeout
> +mmap_size=0。account_memory 内核源 _refresh_expired 写源库
> 故走 connect_sqlite 非只读。
> 偏差两处：①新增 query_only 参数（默认True），VACUUM INTO 快照源传
> False——query_only 会拦目标文件写入（实测 OperationalError），源仍 mode=ro；
> ②新增 busy_timeout_ms 参数（默认10000），audit 快照原等锁30秒传
> 30000 保原语义，不静默缩短。company_space 原 URI 未转义路径
> （含 #/? 即错位），迁入口后由 pathname2url 单权威转义修复。

## 现状实测
第二批37自有读写store迁 `connect_sqlite` 后，裸 `sqlite3.connect` 余33文件：
单入口本体1（sqlite_no_mmap）、读写混合4（key_limits/team_store/company_space/
kernels-audit，读写站点已迁、只读站点待本设计落地）、其余28为只读探针/
备份快照/升级迁移/基准/混沌演练类。守卫棘轮锁定于
tests/test_h_connection_discipline.py，只许减少。

## 为什么不能盲迁 connect_sqlite
`connect_sqlite` 会切 journal_mode=DELETE 并写 mmap/synchronous/busy_timeout
pragma。对只读探针（mode=ro URI 打开他人/快照/待检库）：
1. 切 journal 会改被检库文件头，探针变写者，破坏取证/校验语义；
2. mode=ro 下切 journal 直接失败，探针全线报错；
3. 打开不存在路径的读写连接会创建空库，掩盖"库缺失"真状态；
4. WAL 库只读打开依赖 -wal/-shm 可读，语义与 DELETE 库不同，须显式处理。

## 设计：connect_sqlite_readonly（已实现）
位置 src/common/sqlite_connection.py，与 connect_sqlite 并列唯一入口。
- 入参：path（str/Path）、timeout=5.0、immutable=False、row_factory=False。
- URI 构造单权威：pathname2url 转义 + `?mode=ro`（immutable 时加
  `&immutable=1`，仅调用方保证文件静止时可用，如备份快照校验）。
- 打开后只设连接级 pragma：`query_only=ON` 读回校验、`busy_timeout`
  （默认10000）、`foreign_keys=ON`（读一致性）；绝不设 journal_mode/
  mmap_size/synchronous（文件级/写语义）。
- 缺失文件：sqlite 原生 OperationalError 大声失败，不创建、不降级。
- WAL 库：不切模式；-shm 不可写时由调用方选 immutable 或先拷贝快照，
  入口不静默改文件。
- 返回连接调用方负责关闭；与 connect_sqlite 同纪律失败关连接。

## 迁移顺序（逐类真跑，不整批盲迁）
1. 纯只读探针：cli/backend_suggest_a/diagnostics/documents-sqlite_job/
   employees_ext/task_unify_residual/durability/spaces-adapter/db_guard/
   upgrade-compat/startup_migration/agent_registry/oss_tools/boot_report/a2a。
2. 读写混合4文件的只读站点（已迁：key_limits 旧库迁入源、
   team_store 备份校验、company_space bots 只读查、audit 5站点
   含 immutable 探针与30秒快照）。
3. 备份/快照类（已迁11文件）：源走 readonly、backup() 目标走
   backup_target、工作写连接走 connect_sqlite、探针走 readonly。
4. 不迁并登记理由：benchmarks/sizing（裸连接基准本体）、
   reliability/chaos_drill（故意持锁/短超时语义，busy_timeout 会改演练）。

## 验收（实现批）
- 单测：ro 打开不改文件 mtime/头、缺失大声失败、query_only 写拒绝、
  WAL 库只读可读且模式不变、immutable 快照、路径含空格/# 转义。
- 每迁一类跑对应模块既有测试；守卫清单同步删行；QG 按 SHA 复查。
