# PLUGIN-CHECK-C 20261227 插件残留面续批

范围：plugin-check（内核注册表/manager）、plugin-check-b
（external_plugins/gateway/base）已判定面未重做。本批残留：
sandbox models/store、version_registry 错误面。探针先实证。

真缺陷与修复（唯一权威 `src/common/sandbox_value.py`：
`metadata_or_empty` 委托 log_value.judged_jsonable 丢 secret 键、
`text_or_empty(high=)` 有界身份文本）：
1. metadata secret 键（api_key/token/password，含嵌套）原样
   落盘进 executions.json 与哈希链。现判定清洗，secret 键丢弃。
2. plugin_id/sandbox_id/execution_id 无界文本照收。现钳 200。
3. store 路径容器/int/None 裸 TypeError 崩、空串读 cwd。
   现人话 ValueError 不回吐，Path 合法接受。
4. version_registry rollback 错误回吐容器 name/version repr
   （含 secret）。现中性 "unknown version"。

输出 stdout/output 无界为既有口径（max_output_size 可选上限），
未截断，避免破坏哈希链往返。

验证：守卫先红 4 后绿 4；回归 plugin b/sandbox/five24
20 passed（--noconftest 高载标注，AUDIT_DB_PATH 环境补齐后
plugin 首批 4 passed）；ruff F,E9 净。存量坏行只清洗不回写
不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
