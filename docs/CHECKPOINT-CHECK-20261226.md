# CHECKPOINT-CHECK 2026-12-26 检查点核查

范围：批处理检查点（`CheckpointedBatch` 输出行/检查点文件/
续跑）与审计链后台 checkpointer（构造/统计/tick 判定）。
执行 journal 检查点行归 journal_value（interval/payload 判定
委托之，不复制）、审计链验证归其既有权威，不重做。已查安全
未重做：原子写 tmp+replace+fsync、跨进程锁、损坏/缺失显式
报错不静默重做、后台单线程幂等启动、tick 不抛进宿主。

## 真缺陷与修复（新唯一权威 src/common/checkpoint_value.py）

1. **构造形状无判定**：`interval=True/1.5` 照收、`"x"` TypeError
   崩、list scope/NaN 锁超时骑行进检查点、env 间隔
   999999999999 照收。现 interval 走 journal 权威真整数界、
   scope 单行、锁超时有限带宽、路径形状判定，非法 ValueError；
   env 垃圾/超界回默认、默认本身垃圾回 100。
2. **items/result 形状**：裸字符串 items 逐字当项（"ab" 跑 a、b）、
   list item str() 化成 repr 身份、非 JSON result 中途 TypeError
   崩且已写行无检查点（后续续跑恒判损坏）。现 items 先全判
   （裸串拒绝、id 单行文字）、result 须 JSON 原生有界映射，
   拒绝前先把已落盘行检查点，续跑不读损坏。
3. **存量行/检查点文件骑行**：输出 id `1` 与 `"1"` str() 碰撞、
   检查点 `version=True`+异 scope+垃圾 interval/last_id 照样
   verify 通过。现输出 id 只认单行文字（坏行 fail-closed）、
   检查点文件全形状判定且绑 scope，非法 CheckpointCorruptError。
4. **checkpointer 构造强转**：`segment_events="5000"/1.9/True/-5`、
   `daemon="false"` 照收。现真整数带宽、daemon 真 bool，
   非法 ValueError。
5. **统计崩/负扣**：垃圾 events_checked 崩 record、负数把合计
   扣成负、list status unhashable 崩、failures repr 无界。
   现计数垃圾/负读 0、status 词表外读 failed、错误文本有界。
6. **tick 假绿**：`rooted_at_genesis="false"` bool() 读成已扎根、
   uncovered/invalid 负数读成完整、`segment_verified="false"`
   旧读法靠真值。现 rooted 只认真 True、覆盖计数只有真 0/None
   才证完整、segment_verified 只认真 True，余者 degraded/failed。

## 验证
新测 tests/test_checkpoint_check_20261226.py 先红（权威缺失）
后绿 6；回归 runner-checkpoint+checkpointer 32 passed +
3 环境红（--noconftest 无 AUDIT_DB_PATH，设临时路径复跑绿，
如实标注，终态以 CI 为准）；flake8 改动文件净。

登记残留：存量坏输出行不回写（fail-closed 待人工/重建）；
输出文件整读入内存既有局限未动；worktree 稀疏检出
（src/tests/docs/sidecar，主机配额满）。

如实未验：CI 终态、全量 conftest、常驻旧树未含修复。
