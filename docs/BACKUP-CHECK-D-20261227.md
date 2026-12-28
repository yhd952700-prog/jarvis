# BACKUP-CHECK-D 20261227

范围：升级备份残留面——`src/upgrade/backups.py`
verify/restore_data/backup_data/backup_code/restore_code
入口形状与清单判定。backup-check/b/c、restore、snapshot
导出条目已判定面未重做，探针只临时目录先实证。判定委托
既有唯一权威（backup_value/snapshot_value/upgrade_value/
atomic_value strict JSON），不另立副本。

## 真缺陷（探针实证）
1. 空/垃圾 sha256 照过 verify（`if expected and ...`），
   篡改文件冒充已核验备份；重复条目照过。
2. 清单非 dict/条目垃圾 AttributeError 裸崩，容器
   kind/relpath repr（含 secret）进错误文案；空 backup_dir
   读成 cwd 扫当前目录。
3. restore_data 符号链接条目把备份目录外文件恢复进数据
   目录，`sqlite="false"` 真值读成 SQLite 写后才校验失败
   （恢复一半）；坏条目在后同样半恢复。
4. 清单重复键 last-wins 翻转 `secrets_excluded`，跨机
   恢复预检被绕过（旧密文配新密钥）。
5. backup_code 裸串 roots 逐字拆、可预测 `code.zip`
   预置符号链接跟随覆写目录外文件。
6. backup_data 垃圾路径裸崩/照收，裸串 extra_files
   逐字拆。

## 修复
- 清单有界（16MiB）严格 JSON（重复键/NaN 拒绝）、只认
  dict、链接清单拒绝；条目 kind/relpath/sha256 全判定
  去重封顶，空哈希绝不算核验。
- 条目源文件须备份 kind 目录内普通文件，链接/父目录
  链接逃逸拒绝；restore 先全量校验再写，sqlite 只认真
  True。
- 入口路径全判定（空/容器/垃圾中性拒绝零回吐）；roots/
  extra/exclude 裸串是一个来源绝不逐字拆。
- code.zip 先写不可预测临时文件校验后原子替换，预置
  链接不跟随、失败不留半成品。
- 跨机预检清单在场却严格解析失败 fail-closed。

## 验证
守卫 `tests/test_backup_check_d_20261227.py` 先红 6 后绿
6；窄回归守卫+backup 前四批+backup_root+secret_exclusion
+snapshot **55 passed / 4 红**为本机缺 go-engine 既有
环境（--noconftest 高载标注，终态以 CI 为准）；ruff
F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号恢复。
