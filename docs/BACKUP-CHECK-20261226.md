# BACKUP-CHECK 20261226

范围：备份残留三面——restic 引擎、SRE 灾备记录、账号凭据包。
backup-check-b（元数据/留存/管理器）、restore-check（e11/a2a/cloud
恢复）、snapshot-check（云快照/restic seed/id）、KDF 归档头已覆盖面
未重做，探针先实证。

## 真缺陷（探针实证）
1. restic：空 manifest 对账 `ok=True checked=0` 假通过；manifest
   穿越/绝对键读 target 外文件哈希冒充对账；sources 裸串逐字拆成
   单字母路径、容器 source repr 进 argv；repo 容器崩 TypeError；
   JARVIS_RESTIC_BIN 指向目录照认。
2. 灾备记录：payload/resource_snapshot 非 dict 照存、恢复
   success=True 却回 {}（假恢复）；NaN payload 照过；backup_id
   穿越/容器 repr 进路径与错误文案；backup_dir 容器崩；容器
   integrity_hash repr（含敏感字段）骑行进错误文案。
3. 凭据包：容器 password str() repr 成口令封包；payload
   default=str 把 object() repr、NaN 静默骑行；bundle_id_of 容器
   崩/repr 成回执键；kdf.iterations 头部被忽略（篡改 100k/float/
   字符串照样按常量派生解密）；seal_bundle_to_file 输出同源路径
   先截断明文封出永不可导入的包；空 payload 文件封出不可导入包。

## 修复
扩唯一权威 `src/common/backup_value.py`（路径/sources/manifest/
口令/JSON 对象/KDF 迭代判定，通用文本委托既有判定）：
- restic：repo/target/sources 判定（裸串一个来源、空/容器拒绝）；
  manifest 非空、相对键、真 sha256；候选须在 target 内，同名多
  命中不猜；env 二进制须是文件。
- 灾备：记录直构判定；create/restore payload 须真 JSON 对象；
  id 穿越/容器 fail-closed 且不骑行；hash 错误文案不带原文。
- 凭据包：口令只认真 str；payload 真 JSON 对象（allow_nan=False）；
  bundle_id 判定；iterations 真 int 有界且按头部派生，seal 抬
  600k（旧 200k 包按头部兼容解密）；salt/nonce 长度判定；
  同路径封包与空文件拒绝。

## 验证
守卫 `tests/test_backup_check_20261226.py` 先红 8 后绿 8；
disaster + backup-check-b + snapshot + KDF 回归 40 passed
（--noconftest 高载标注，终态以 CI 为准）。账号备份流式/导出
两文件 5 passed / 5 红为 --noconftest+sparse 树既有环境红
（error_types/scripts.gen_local_cert 缺失），非本批面。

残留：存量坏记录不回写（删数据待 Hughes 批）；CI 终态、全量
conftest、常驻旧树、真 restic 二进制/真账号恢复、Windows
真机未验。
