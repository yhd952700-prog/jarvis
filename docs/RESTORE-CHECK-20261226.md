# RESTORE-CHECK 20261226
恢复残留面形状判定唯一权威 src/common/restore_value.py（委托 upgrade/backup）。
- e11 restore_items：时间窗真 ISO 判定（垃圾/倒置 400）、容器 created_at/id/trigger/action/bot_id 不 repr 骑行、dry_run 直构赋值只有真 True 演练。
- a2a：restore_latest dry_run 判定、restore_backup_by_id id/collection 判定（路径穿越拒）、演练记录清洗（ok 只有真 True）、恢复/回滚 success 只有真 True。
- cloud restore_snapshot：snapshot_id/passphrase/actor 判定后才加载。
未验：CI 终态、全量 conftest、常驻旧树、真账号恢复、Windows 真机。

续批 b（restore-check-b）：CLI 恢复计划/回收站记录/项目恢复形状，判定扩 restore_value 唯一权威（judged_sources/entry_size/entry_path/restore_id/clean_trash_record）。
- CLI restore_backup 入口：容器 backup_id/sources/target/password 整单拒绝不回吐、裸串 sources 是一个源不逐字拆、穿越 id 拒。
- _plan_restore：exists/deleted/from_parent 只有真 True（"false" 不假存在/不假墓碑）、files 非 dict 跳过不崩、size 垃圾/负数条目跳过不假字节、容器 selected/path 绝不 repr 当落盘路径或回显、包内源机根路径判定。
- 回收站：_read_trash_record 读面清洗，容器 account/space/path/stored_name 绝不 repr 骑行进可见性/列表/恢复，垃圾 deleted_at 读 None；backup_id 只认真文本。
- 项目：get/exists/archive/restore/delete/add_goal/remove_goal id 判定（不可哈希不崩），存量非 dict 行/非 list goal_ids fail-closed。
未验：CI 终态、全量 conftest、常驻旧树、真账号恢复、Windows 真机。

续批 c（restore-check-c 20261227）：backup_manager.restore_backup
归档内形状 + 父链 + 篡改 meta，判定扩 restore_value 唯一权威
（parse_archive_json/clean_archive_data）。
- 归档旗标只有真 bool：deleted="false" 不删真文件、exists="false"
  不恢复、from_parent="false" 不假成功、sqlite="false" 不删
  sidecar；任一垃圾整包拒绝（写第一个文件之前）。
- 容器 content 绝不 repr 落盘、size bool/串不冒充、未知 type
  不假成功、非 dict data/files 不崩不回吐、重复 JSON 键/
  NaN/Infinity 整包拒绝、归档读/解压 2GiB 有界。
- 父链环/深度≥64 拒绝不递归崩；篡改 meta（容器 file_path、
  裸串 sources、compressed="false"）用时复判定，报错中性
  不回吐归档内容/路径。
未验：CI 终态、全量 conftest、常驻旧树、真账号恢复、Windows 真机。
