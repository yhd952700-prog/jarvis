# JARVIS 备份与恢复 Runbook（2026-12-17 演练定版）

## 三条备份路（别混用）
| 路 | 入口 | 加密 | 用途 |
|---|---|---|---|
| 每日自动备份 | 03:00 排程 / 备份页「立即备份」 | AES-256-GCM，密钥 `backup.key` 机器绑定（Windows DPAPI） | 同机回滚；换机打不开 |
| 口令加密备份（换机/灾备） | CLI `backup create --encrypt` | 口令 PBKDF2-HMAC-SHA256 200k + AES-256-GCM（`.lhbak`） | 换机迁移、异地留存；本 runbook 主路 |
| 账号 bundle | 账号导出/导入 API | 口令加密、按账号过滤 | 单账号数据迁移，非整机恢复 |

## 包里有什么 / 没有什么
- 有：全部 SQLite 库（`VACUUM INTO` 一致快照，不带 `-wal/-shm`）、工作区文件/附件、`config/`、vault 凭证**密文**（`*.bin`）、身份/会话材料（仅口令加密包）。
- 永不入包：`model_config.key`、`model_registry.sqlite3`（模型 Key）、`master.key`/`master.kek`（vault KEK）、`backup.key`（自动备份密钥）、数据目录内嵌套的 `backups/`。
- 因此恢复后必须：①到「设置 → 模型与 Key」重新填模型 Key；②vault 旧密文在没有原 KEK 时不可解——要么单独托管 KEK（不与备份同放），要么恢复后重新录入凭证。网关首次启动会生成新的 `master.key`/`model_registry.sqlite3`，那是新密钥，不是恢复回来的。
- 明文备份（不加 `--encrypt`）自动跳过凭据文件，只适合本机临时留底，**不要**用于换机/异地。

## 备份（口令路）
```bash
# 注意：backup create 会直接改动数据（新建备份包），执行前先备份/确认数据目录指向正确
export JARVIS_DATA_DIR='<数据目录>'        # 不设则用平台默认数据目录
export JARVIS_BACKUP_PASSWORD='<强口令>'   # 不写进包、不写日志；丢失无法恢复，无后门
python -m src.cli backup create --encrypt --description '灾备 2026-12-17'
python -m src.cli backup list
python -m src.cli backup verify <backup_id>   # 带口令时另加 --password
```
把 `.lhbak` 拷到另一块盘/异地；口令与备份分开保管。备份与数据同盘 = 磁盘坏了一起丢。

## 恢复到新目录（换机/灾后，推荐）
前置：停掉目标机网关；目标目录必须是**空目录**（非空直接拒绝，防拼接数据）。
```bash
# 注意：backup restore 会直接改动数据（写回全部数据），执行前先备份目标机现有数据
export JARVIS_BACKUP_PASSWORD='<强口令>'
python -m src.cli backup restore <backup_id> --target <新数据目录>
# 然后以 JARVIS_DATA_DIR=<新数据目录> 启动网关，打开工作台核对公司/员工/聊天/任务/审批
```
- 错口令、包损坏/截断/被篡改、包内越界路径：都在写盘前拒绝，目标目录不动。
- 逐文件 sha256 预检：任一文件对不上整包拒绝，不半恢复。
- 原地恢复（不加 `--target`）会覆盖现有数据；优先用备份页恢复（自动先备恢复前快照、失败自动回滚）。

## 演练（每季度 / 大版本前）
GitHub Actions `backup-restore-e2e` 工作流（push 相关路径 / 手动
`workflow_dispatch`）在隔离临时目录真跑现行契约五面：本节 ops 演练
（回环 local-session 主人入口）、`db_migration_drill`
（alembic 矩阵+恢复哈希）、CLI full-manager Go 哈希演练、
`backup_migration_e2e`（主人 bundle scope all/self 导出→全新目录
导入、错口令/篡改/损坏拒绝、磁盘满重试、marker 换机；模型 Key
不随包、导入后须重填）、`backup_routes_diff_e2e`（界面 bundle 与
CLI 整机包差分、目标目录三情形、源机路径残留扫描、附件 sha256），
日志含 `RESTORE_HASH_EVIDENCE` /
`ACCEPTANCE_RESTORE_HASH_EVIDENCE` / `ROUTES_DIFF_HASH_EVIDENCE` 行。
仍为 NOT_VERIFIED：`backup_cross_version_e2e` 需 0.1.0 dist 归档
（不在仓内），归档入 CI 后再接。
本地手动跑：
```bash
TMPDIR=/tmp python scripts/ops/backup_restore_drill.py --port 18773 --evidence drill.json
```
隔离目录播种两公司/Space/员工/聊天/任务/审批 → 口令加密备份 → 删除隔离副本 →
错口令与损坏包各拒一次 → 恢复到新目录 → 启动网关核计数/哈希/跨 Space 隔离/审批历史。
2026-12-17 实测：16/16 PASS；播种 24.9s、备份 0.13s（168,871 B）、恢复 0.10s
（21 文件/1,021,245 B）、恢复后网关核验 15.6s、总 41.0s；计数恢复前后全等
（公司2/Space2/记录3/员工2/聊天2/任务2/审批2，其中已批准1）。

## 故障处置
- 「口令错误，或备份包已损坏」：先确认口令；仍失败回源机重新导出，不要反复试错口令猜。
- 「目标目录不是空目录」：换空目录；确要原地恢复走备份页（有恢复前快照）。
- 恢复后登不进去：确认 `JARVIS_DATA_DIR` 指向恢复目录、模型 Key 已重填、vault 凭证已重录/KEK 已单独恢复。
- 自动备份打不开（换机）：`backup.key` 机器绑定本就如此，改用口令加密包。

## 恢复钥匙（Hughes 2026-12-21 批准口径）

备份只放本地、加密；恢复钥匙由机主本人手写保管，不上云、不进聊天、不与备份同放。

- 导出（源机，备份密钥已存在时）：`backup recovery-export`（口令经 `JARVIS_BACKUP_PASSWORD` 或 `--password`，至少 8 字符）→ 打印恢复钥匙文本，机主手抄/打印保管；口令只记在机主手写纸上，程序不保存。
- 导入（新机）：`backup recovery-import --input <钥匙文本文件>` + 同一口令 → 归档密钥按新机机器绑定重新包裹落盘，旧的本地加密自动备份随即可恢复。本机已有不同密钥时默认拒绝覆盖，确认才加 `--overwrite`（现有备份随之作废）。
- 错口令/文本抄错：fail-closed，不写任何文件。恢复钥匙文本不含明文密钥，没有口令打不开。
