# BACKUP-CHECK-B 20261226

范围：备份元数据/留存/恢复结果/统计/管理器形状面（sidecar 与归档头
不可信输入）。age 加密、KDF、恢复演练、机器绑定迁移已覆盖面未重做，
探针先实证。

## 真缺陷（探针实证）
1. `BackupMetadata.from_dict`：`encrypted="false"`/`compressed="false"`
   bool() 真值读成已加密/已压缩（假加密）；backup_id/checksum/
   description 容器 str() repr 骑行；timestamp bool/NaN/字符串照收；
   metadata 内 token/approval_id 与垃圾 encryption_format 骑行进
   sidecar；sources 裸串逐字拆崩。
2. 直构无判定：枚举串/sources 裸串 to_dict AttributeError 崩面，
   负 size、假值旗标照存；变异后垃圾 to_dict 原样骑行。
3. `RetentionPolicy` 垃圾照存：policy_type 裸串、max_backups=True、
   负天数、always_keep_full="false" 真值读进留存判定 IPC。
4. `RestoreResult` success="false"、负计数、NaN 时长、容器
   error_message 照存，status 裸串 to_dict 崩。
5. `BackupManager`：exclude_names="backups" 逐字拆成单字母集合，
   排除不掉 backups 目录（备份套备份）；encryption_enabled="false"
   真值读；compression_level 垃圾照存；source_paths 垃圾键/值崩面；
   get/verify/restore 垃圾 id（不可哈希）崩。
6. `format_backup_time(True)` 编出 1970 时间；字符串时间戳照读。
7. CLI 归档头 `_metadata_from_archive` bool(payload) 假旗标真值读，
   容器 backup_id/description repr 认领。

## 修复
新唯一权威 `src/common/backup_value.py`（旗标/计数/文本委托
upgrade_value/sanitize_value，尺寸大备份不封 1e9）：
- 四模型直构同判定、枚举串归一、垃圾 ValueError；to_dict 清洗
  变异后垃圾（假旗标归假、敏感键剥离、encryption_format 只认
  age/legacy-lhbak/plain）。
- from_dict：假旗标归假、坏 checksum 归空（校验必失败不假过）、
  容器文本归空/None、坏 id/类型/状态/来源/时间戳拒绝（扫描跳过）。
- 管理器：exclude 单名按单名读、来源键/值判定、压缩等级 1-9、
  加密旗标只认 bool、密钥只认 bytes；查找面垃圾 id 读
  None/False/失败结果不崩；列表过滤枚举串归一、垃圾拒绝。
- 自动备份时间只认真时间戳；资源让路只有真 True；列表/状态/
  演练读面清洗。CLI 归档头原样传判定，垃圾不认领。
- 既有契约保留：max_backups/max_age_days=0 合法（全删+
  always_keep_full 保最新全量）；checksum 任意无空白短文本。

## 验证
守卫先红 11 后绿 15 passed；backup comprehensive + retention
hygiene + 守卫 66 passed（--noconftest 高载标注，终态以 CI 为准）。
本机 venv 缺 pyrage/Go 引擎二进制：age/恢复演练/CLI 加密相关
12+2 红为既有环境红，非本批引入（如实标注）。

残留：存量坏 sidecar 不回写（删数据待 Hughes 批）；CI 终态、
全量 conftest、常驻旧树、Windows 真机恢复未验。
