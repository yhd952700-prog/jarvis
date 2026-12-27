# BACKUP-CHECK 20261227

范围：auto_backup 入口形状 + CLI `_resolve_sources` 残留面。
backup-check/b（restic/灾备/凭据包/元数据/管理器）、restore、
snapshot、crypto/recovery/age 已判定面未重做，探针先实证。

## 真缺陷（探针实证）
1. data_dir 容器/None/int/bytes/list 在 load/list/status/drill/
   sources/daily/snapshot 全入口 TypeError 崩；空串读成 cwd
   （误备当前目录并在 cwd 生成 backup.key/backups），空白/NUL
   同类崩或误向。
2. `backup.key` 是目录时 IsADirectoryError 未捕获，status
   `key_exists=True` 误导；短/坏密钥文件回吐英文底层
   ValueError 原文。
3. `knowledge` 是文件时被纳入备份源（exists 非 is_dir）。
4. data_dir 是文件时 list/status/drill NotADirectoryError 崩。
5. CLI `_resolve_sources` 裸串逐字拆（"config" 读成
   user_data）、容器/int/None 项崩、空项把 USER_DATA 来源
   改写成 `Path(".")`（cwd 入包）。

## 修复
判定委托唯一权威 `src/common/backup_value.judged_backup_path`，
不新建第二权威：
- auto_backup 全入口 `_judged_data_dir`：垃圾/空/NUL 人话
  ValueError 不回吐，已存在非目录 fail-closed。
- 密钥文件非文件/读失败/损坏一律中文 ValueError；status
  `key_exists` 只认真文件。
- knowledge 只认目录。
- CLI 裸串一个来源，项判定后才改写来源表，垃圾拒绝且
  来源表不变。

## 验证
守卫 `tests/test_backup_check_20261227.py` 先红 5 后绿 6；
backup-check/b + recovery + drill 回归同跑 39 passed
（--noconftest 高载标注，终态以 CI 为准）。

残留：存量坏行不回写不删（Hughes 已批删坏行，须备份+清单+
CI 绿轮）；CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号恢复未验。
