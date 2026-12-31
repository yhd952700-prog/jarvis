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

## 续批 c（云快照残留面 20261227）

探针先实证，前两批已判定面未重做：

1. **文件名/meta 不一致删错快照**：A 文件的 meta 自称 B 时清单
   重复列 B，修剪按 meta 编号删掉真 B、留 A 孤儿。现清单只认
   文件名与 meta 编号一致的 sidecar（坏 sidecar 跳过不删）。
2. **垃圾 created_at 顶替最新**：排序按可改坏文本，未来垃圾时间
   把旧快照顶成 latest、修剪真新快照。现排序只认编号时间戳。
3. **修剪/删除假报**：unlink 失败照样报 pruned；删除包体是目录
   时裸崩 IsADirectory。现失败不报 pruned、删除中性报错不记
   事件，包体没删掉就留清单仍可见可重试。
4. **create 结果垃圾**：bundle_bytes 容器崩 int()，容器
   bundle_id/scope/notice 骑行 meta/审计/回包。现判定扩唯一
   权威 `clean_create_result`，scope 用已判定入参、bundle_bytes
   用密封文件实长；同秒编号碰撞换后缀不覆盖已有快照。
5. **restore 结果非 dict 裸崩**：现中性报错，结果先拷贝再标注。
6. **包体实长不对账**：meta bundle_bytes 与实长不符（sha 对上）
   照样进恢复。现 `bundle_size_matches` 须对账。

判定扩唯一权威 `src/common/snapshot_value.py`
（meta_filename_matches/bundle_size_matches/clean_create_result，
meta_sort_key 改编号戳）。守卫
`tests/test_snapshot_check_c_20261227.py` 先红 7 后绿 7；
回归 snapshot a+b+c+cloud 23 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。存量坏 sidecar 不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量
conftest、常驻旧树、真账号快照恢复、Windows 真机。

## 续批 d（双引擎快照适配 20261227）

探针先实证两适配全中，备份快照 a/b/c 已判定面未重做：

1. **信封骑行**：容器 space repr（含 secret）进 IPC、十万字照收。
   现有界单 token，垃圾读 `global_legacy`，垃圾 build Space 仍拒。
2. **build 垃圾**：unhashable method 崩、未知 method 回吐、裸串
   params 崩、secret 键 params 骑行。现全判定 fail-closed 中性
   报错，secret 键丢弃；org 数值等值 token 事实保活。
3. **unwrap 崩/回吐**：非映射 response/error 崩、容器 error
   repr 回吐。现中性判定，真 TS 拒绝仍 typed 带 reason。
4. **sidecar**：垃圾信封触达 sidecar、异常原文回吐、非映射
   outcome 崩。现垃圾零触达，只留类型名，malformed fail-closed。
5. **verdict 回填未判定**：`has_instance="false"`、负 ref 回绕、
   容器 code 崩。现只认 TS 核真发形状，垃圾中性 contract 拒绝。

判定扩唯一权威 `src/common/snapshot_value.py`，信封委托
`failure_value`、params 委托 `token_value` 不另立副本。守卫
`tests/test_snapshot_check_d_20261227.py` 先红 5 后绿 5；窄回归
snapshot a/b/c/d+dual 两套 34 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。存量坏行不回写不删（Hughes
已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
