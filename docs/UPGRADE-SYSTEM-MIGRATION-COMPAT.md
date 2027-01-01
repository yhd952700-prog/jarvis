# 升级制度线B：迁移 / 备份恢复 / 兼容矩阵（2026-12-18）

依据 Hughes《正式发布与持续升级制度》任务书。执行器不变（alembic +
`startup_migration` + `backups` + `compat`），本线补登记与门禁层：
`migration_registry.py` / `compat_matrix.py` / `release_record.py`。

## 迁移版本化清单（Schema/API/配置/凭证）

| ID | Kind | From→To | Destructive | Reversible | Summary |
|---|---|---|---|---|---|
| alembic-001-011 | schema | 0.1.0→1.0.0 | False | True | Alembic chain 001..011 (app tables, workflow steps, runtime baseline, task due date, usage space columns, db_only owner columns, FK ondelete/indexes, db_only runtime-ALTER columns); upgrade head only |
| data-schema-marker-v2 | schema | 0.1.0→0.1.2 | False | False | data-schema.json marker v2; older code refuses newer data unless --allow-data-downgrade is explicit |
| credential-dpapi-wrap | credential | 0.1.1→0.1.2 | True | False | integrity.key / model_config.key / app.env secrets wrapped (JARVIS-DPAPI-1:); legacy plaintext read would silently fail |
| audit-hmac-chain | schema | 0.1.1→0.1.2 | False | False | audit chain alg hmac-sha256; old verifier fails loudly |
| vector-dim-fingerprint | schema | 0.1.1→0.1.2 | True | False | knowledge vector index carries dimension fingerprint; silent truncation in old code is refused by compat check |
| api-deprecation-register | api | 1.0.0→2.0.0 | False | True | 196 candidate APIs under deprecation observation, none deleted (API-DEPRECATION-REGISTER); removal is a future MAJOR with its own registered entry |
| config-program-data-split | config | 1.0.0→2.0.0 | False | False | program/data separation: user data never lives in the installer-overwritten directory |

规则（代码强制，fail-closed）：
- 未登记迁移拒绝执行；破坏性迁移须 Hughes 授权引用（保留决策）。
- 禁清空重建（wipe_rebuild 直接拒绝）；原地迁移 + 备份 + 验证。
- 不可逆迁移必须声明向前修复路径；不假设向下回滚，恢复 = 向前修复或备份恢复。
- 升级前固定序列：自动备份 → 验证备份 → 恢复演练（副本）→ 原地迁移 →
  迁移后验证 + 健康检查 → 提交。

## 兼容矩阵现状表（插件/Connector/Provider/DB/API/配置/凭证/签名）

| Surface | Component | Status | Min version | Note | Evidence |
|---|---|---|---|---|---|
| plugin | plugin discovery + surface (t2/t3) | partial | 1.0.0 | discovery/surface wired; third-party plugin compat window not yet frozen for 2.0 | src/gateway/plugin_migration.py |
| connector | Connect Apps centre (96 apps) | partial | 2.0.0 | three-level permission fail-closed; real OAuth per-app verification pending Hughes credentials | docs (Connect Apps centre, 2026-12-17) |
| provider | Model Hub provider adapters | partial | 2.0.0 | extensible adapter, dynamic model discovery; DeepSeek live verified, Claude/GPT/Gemini keys pending Hughes | JOURNAL-deepseek-live-20261217.md |
| db | SQLite + alembic 001-011, data-schema v2 | verified | 0.1.2 | upgrade head + backup/verify/restore drill; downgrade refused without explicit flag | alembic/versions, src/upgrade/dataversion.py |
| api | OpenAPI surface + deprecation register | partial | 1.0.0 | 196 candidates observed, none deleted; removal only via registered MAJOR migration | API-DEPRECATION-REGISTER.md, openapi.yaml |
| config | program/data separation, app.env | partial | 0.1.2 | secrets wrapped from 0.1.2; data dir outside installer-overwritten tree | src/upgrade/compat.py |
| credential | DPAPI-wrapped keys, vault_ref | partial | 0.1.2 | machine-bound wrap; vault gated by Hughes approval bound to item+Space; legacy downgrade path in compat.py | src/upgrade/keyformat.py |
| signing | installer / update package signing | unverified | 2.0.0 | formal 2.0.0 package delivered unsigned (stated plainly); signing cert present in tree, release signing not yet gated | signing/, src/upgrade/manifest_trust.py |

状态口径：verified=有真实测试证据；partial=已接线未全验；unverified=未验。
禁未验证外部脚本；敏感兼容决策 Hughes 保留。签名现状：2.0.0 正式包未签名
（已明示），发布签名门未建——列 unverified，不冒充。

## 语义版本与每版记录

MAJOR/MINOR/PATCH，步进规则代码校验（不跳号、不倒退）。每版记录字段：
版本/Commit/变更/依赖/Schema/API/兼容/构建时间/SHA256/测试，模板
`releases/TEMPLATE-RECORD.json`，结构见 `releases/README.md`。
当前 2.0.0 不作可信基线（baseline_trusted=false），修复验收后再建基线。
注：树内 `src/version.py` APP_VERSION 仍为 1.0.0，与 2.0.0 发布号的统一
归版本统一线，本线不改版本号。

## 发布前 12 验收与八件套

清单落盘 `releases/CHECKLISTS.md`；兼容 snapshot 与记录校验的唯一入口是既有升级 CLI：`python -m src.upgrade compat-matrix --out <snapshot.md>`（八件套 #5，先校验八面齐全才渲染）、`python -m src.upgrade release-record --record <RECORD.json> [--previous-version X.Y.Z]`（`ReleaseRecord.validate()` 任一缺项即拒绝，tag 须与 version 一致）。测试不过不发布。
