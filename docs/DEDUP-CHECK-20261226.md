# Dedup check 20261226 — 重叠/补丁四组处置

Hughes 问「代码没有重叠跟补丁吧」。实查四组同名双份，本批处置：

## 已删旧、唯一权威
- **密钥**：`authentication.ApiKeyManager` + `ApiKey`（无生产消费方）删除；
  唯一权威 `src/security/api_keys.APIKeyManager`（落盘/轮换/撤销）。
  `src.security` 导出同步删，3 处测试迁唯一权威。
- **插件登记**：`src/plugins/registry.py`（无生产消费方）整文件删除；
  唯一权威 `src.kernels.plugin.PluginRegistry`（网关在用）。
  旧登记的 stale-instance 合并保存移植进内核 `_save_index`
  （磁盘未知行判定后收养、内存行优先），并发契约不丢。
  旧登记独有的 min/max 版本兼容面随退役（无生产调用）。

## 同名改域名（不同职责，不再同名重叠）
- CLI 报表 `cli.CostManager` → `CostReportManager`（跟踪型 CostManager 另有其人）。
- BaseTool 登记曾改名 `BaseToolRegistry`，已于 dedup-check-c 整面退役
  （见下）。

## 如实剩余（不报零）
- 跟踪型 `CostManager` 两份已于 dedup-check-b 合并：唯一权威
  `src/cost/cost_manager.py`，`src/sre/cost/cost_manager.py` 删除。
  口径：按模型 in/out 价表定价、未知模型=None 不入总（扁平价退役）、
  free=self_host/mock/opensource 已知 0、预算按 provider 归属成本+
  Paperclip 裁决（space 作用域）、未知价 unknown_price 不放行、
  usage_by_model 键 provider/model。守卫钉恰好一份。
- BaseTool 两套已于 dedup-check-c 合并退役：删 `BaseToolRegistry`
  与 `src/ai/tools/executor.py`（ToolExecutor）整面（无生产消费方，
  仅测试）；唯一登记/生命周期/执行权威
  `src.ai.tool_registry.ToolRegistry`。`BaseTool` 本体保留为
  builtin 工具契约（plugin_tools 生产消费 Calculator/Knowledge/
  WebResearch），不再自带登记/执行器。
- 补丁重叠总账 A57/B1/C44 不因本批清零；B15 仍在。

守卫：`tests/test_dedup_check_guards.py`（先红 4 后绿）。
