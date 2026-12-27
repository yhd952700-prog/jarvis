# SNAPSHOT-CHECK 20261226

云备份快照残留面核查（backup/restore/checkpoint 主面未重做，探针先实证）。

## 真缺陷与修复

新唯一权威 `src/common/snapshot_value.py`，通用判定委托
upgrade_value/backup_value。

1. **假开启**：settings `cloud_upload_enabled="false"`/`1` 真值读成
   已开启。现只有真 True。
2. **保留份数截断冒充**：retention bool→1、2.9→2、set_retention
   同。现 settings 垃圾回默认 5，set 只认真 int（钳制不变）。
3. **meta 骑行/崩面**：`_public_meta` 容器 snapshot_id/created_at/
   label/scope、负计数、NaN 原样对外；status `int(bundle_bytes
   容器)` 崩。现清洗：坏 id/文本读空、计数读 0。
4. **归属 repr 匹配**：容器 exported_by 与 repr 形 actor 字符串
   相等即放行。现两侧只认文本。
5. **未核验包进恢复**：meta snapshot_id 与文件名不一致、或
   bundle_sha256 缺失时照样 load。现须同 id + 真 sha256 且对账。
6. **restic 形状**：seed 非 bytes 崩 TypeError、summary 容器
   snapshot_id 照登记、restore snapshot_id/manifest 垃圾照跑。
   现判定后拒绝。

## 验证

守卫 `tests/test_snapshot_check_20261226.py` 先红 6 后绿；
`--noconftest` 高载标注，终态以 CI 为准。

## 残留

存量坏 meta 不回写（删数据待 Hughes 批）；CI 终态、全量
conftest、常驻旧树、真账号快照恢复、Windows 真机未验。
