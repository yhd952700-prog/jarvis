# RELOAD-CHECK 20261227 重载核查

范围：重载残留面——ModelRegistry.reload/import、PluginManager
reload_plugin/reload_all_state、ConfigManager.reload、ReloadableCache、
authority_mode 快照重载；refresh/auth-refresh/token/renewal/allowlist
已覆盖面不重做，探针先实证。

## 真缺陷与修复（新唯一权威 `src/common/reload_value.py`）

1. **模型重载不替换**：删掉的模型重载后还在，索引每次重载重复追加；
   一坏行 abort 后面全部；垃圾 cost/status/tags/capabilities 骑行。
   现判定行、fresh dict 交换、坏行跳过、索引重建去重、定价 overlay
   重载重贴；文件损坏保留 last-known，文件消失清空。import 同判定。
2. **插件假成功**：stop/initialize/start 全失败仍报 reloaded 成功；
   模块级 reload_plugin 返回协程却标 bool；reload_all_state 保留已删
   metadata，损坏文件异常原文打印。现逐段真 True 才成功、模块级
   改 async、状态替换/损坏保留/消失清空、错误只留类型名。
3. **配置重载**：返回活 dict，调用方改动污染生效配置；失败路径调
   不存在的 `_load_defaults` 崩，警告打印异常原文（含 secret）。
   现返回副本、补齐默认回落、警告只留类型名。
4. **缓存/权限篡改**：ReloadableCache 篡改 generation 重载崩、非
   callable loader 崩；authority 篡改快照对象当当前模式对外。
   现 generation 判定、loader callable 守卫、快照只认白名单模式。

## 验证

守卫先红 6 后绿 6 passed；回归 mlops+cache-sweep 14 passed
（`--noconftest` 高载标注，pricing sidecar 环境缺失 1 例 deselect，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写（删数据待 Hughes 批）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真插件生命周期。
