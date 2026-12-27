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

## 续批 b（升级快照导出/清单/解析）

1. **导出清单垃圾崩**：非 dict 清单、裸串 entries、非 dict 条目
   原 AttributeError。现 SnapshotError 拒绝、不留目标目录。
2. **未核验文件导出**：条目 sha256 为空时跳过对账照样导出；
   `sqlite="false"` 真值计数。现须真 sha256 且对账，旗标只认真 True。
3. **容器骑行**：kind/relpath 容器 repr 进错误文案，backup_meta
   容器骑行进 snapshot.json、非 dict 崩。现判定清洗不回吐。
4. **重复/逃逸/嵌套**：重复条目双计覆盖、符号链接源指向备份外
   照样导出、目标嵌进备份目录污染备份。现全拒绝（解析后须在
   备份 kind 目录内）。
5. **清单/解析垃圾**：list_backups 非 dict meta、容器/NaN/负数/
   bool 计数、容器 limit 原崩或骑行；backup_id `../outside`/容器
   repr 穿越 backup_root。现清洗读面 + id 单层名判定拒绝。

判定扩唯一权威 `src/common/snapshot_value.py`
（judged_sha256/entry_kind/relpath_text、clean_export_meta、
clean_backup_list_row、judged_list_limit），通用判定委托
backup_value/upgrade_value。守卫
`tests/test_snapshot_check_b_20261226.py` 先红 6 后绿；
`--noconftest` 高载标注，终态以 CI 为准。存量坏清单不回写
（删数据待 Hughes 批）。
