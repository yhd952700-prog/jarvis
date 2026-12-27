# PERSISTENCE-CHECK 2026-12-27

范围: avatar_state/persistence 残留面 (事件日志/快照/恢复/压缩/status);
storage/sqlite/backup/restore/mascot 首批已判定面未重做, 探针先实证。
判定唯一权威扩 src/common/mascot_value.py
(persist_path_or_none/applied_flag/seen_ids_or_empty/meta_seq_or_none),
不另立副本。

真缺陷与修复:
1. db_path 容器/None/数字被 str() 化成 repr 文件名落盘, secret 骑行
   路径与 status; 现只认有界单行 str/PathLike, 垃圾 ValueError 零回吐。
2. clock 垃圾照收: inf/nan/str/bool/天文读数持久化 recorded_at,
   compact 以 inf 截止删光已覆盖日志; 现 clock 须 callable, 读数经
   epoch_or_none 判定, 垃圾回退真实时间, 不落盘不误清。
3. status 篡改快照 max_seq='abc' 崩 int(), created_at='inf' 骑行;
   现 seq_or_none/epoch_or_none 判定读 None。
4. restore applied='false' 文本真值重放被拒事件; meta next_seq
   五千位数字崩 int() 转换上限; 快照/载荷无界 json.loads。现
   applied_flag 只认 1/True, meta_seq_or_none 短位判定, 快照
   16MiB/载荷 1MiB 上限跳坏行。
5. compact 篡改 export next_seq='abc' 崩, seen_event_ids 裸串逐字
   拆; 现 seq 判定, seen 只认 list/tuple 判定 id。
6. record 篡改 seq/payload 中途崩且无回滚, 部分行被下一条 commit
   带入; 现写前判定形状中性失败计数, 事务失败回滚 (关连接亦计数)。

验证: 守卫 tests/test_persistence_check_20261227.py 先红5后绿5;
回归 mascot_persist+mascot_check+本守卫 24 passed, avatar engine+
avatar_check 84 passed (--noconftest 高载标注, 终态以 CI 为准);
ruff F,E9 与 premerge-gate 见 journal。

残留: 存量坏行只跳过不回写不删 (Hughes 已批删, 须备份+清单+
CI 绿轮, 本线未删数据)。未验: CI 终态、全量 conftest、常驻旧树、
真网关重启、Windows 真机。
