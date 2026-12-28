# PRESET-CHECK-C 20261227

范围：预设残留 exact/secret/无界形状；preset-check 20261226（订阅/MCP 目录/vendor）、b 批（双引擎 mcp.presets 适配信封）已判定面未重做。判定仍归唯一权威 `src/common/preset_value.py`（secret 形委托 `session_value.secret_shaped_text`）。

真缺陷与修复（探针只临时目录先实证全中）：
1. evil 容器/状态造形：dict 子类 `get` 造 admin MCP 预设、list 子类迭代造 admin provider/scope、evil-eq status 冒充 official_oauth、evil-eq 空文本读空。现全 exact 类型。
2. 规范化重复键静默覆盖：env/extra params 的 "A" 与 " A " 后者胜。现重复拒绝。
3. 表事实 secret/巨串骑行：secret 形 provider 名/键/base_url/model、5000 字 model 原样进 IPC/问题行。现 secret/隐形/巨串/子类读 None 或 `<invalid>`，短垃圾（如 javascript:）仍过 TS 核心报问题。
4. 自定义预设 secret/隐形骑行：secret label/hint、Zl 标签、str 子类 model、secret base_url 路径照收。现 exact + secret/unsafe 拒绝；api_key 键名仍过 TS 核心拒绝。

验证：守卫 `tests/test_preset_check_c_20261227.py` 先红 4 后绿 5 passed；窄回归守卫+preset 首批/b+mcp_presets+subscription+catalog-e 25 passed / 4 红为稀疏树环境（stash 基线同红已核，`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
