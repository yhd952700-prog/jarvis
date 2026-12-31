# TEMP-CHECK 2026-12-27

范围：可预测临时文件名残留面。prune-check（temp_sweep stamp/取证/goal 临时/instance 清理）、atomic 本体已判定面未重做，探针只临时目录。

## 真缺陷与修复
多处以 `<target>.tmp` / `<target>.json.tmp` / `.{name}.tmp-{pid}` 等可预测名 plain write/open 后 replace，预置符号链接可跟随覆写数据目录外文件（守卫实证 victim 被覆写）。全部迁移 `src/common/atomic_write.py` 唯一权威（mkstemp 不可预测、新文件 0600、符号链接目标整体替换不跟随）：governance_control、recovery_key、auto_backup、fulltext_search、backend_suggest_a、tray_state、repair、desktop service 端口、device_registry、external_plugins、cloud_backup、weights、sync state、checkpoint、process_supervisor、tus 记录、workbench 头像、death_report 四写、audit_reconciliation、inclusion_proof、chain_key、diagnostics 诊断包（内存 zip 后 atomic bytes）、logging scrub。另：backend_suggest_a 符号链接 blob 不再算 deduplicated（原读目录外内容）；desktop service/diagnostics 可写探针改 mkstemp；audit 备份 staging 复制名加 uuid。

## 验证
守卫 `tests/test_temp_check_20261227.py` 先红 4 后绿 4（功能探针 3 + 全仓静态扫描无可预测临时写名）；窄回归守卫+checkpoint+recovery_key+tus+cloud-b+sync-c+tray **45 passed**（`--noconftest` 高载标注，终态以 CI 为准；external_plugins 套稀疏树缺 error_types 收集 error 未终态）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
