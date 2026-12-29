# BILLING-CHECK-F 2026-12-28

范围：账单残留新形状；billing a–e、usage/cost/budget/metering 已判定面未重做。探针只临时目录先实证。判定仍归唯一权威 `src/common/billing_value.py`，命名实体委托 grant、边缘委托 principal、编号敏感键归 log 权威，不另立副本。24 家嘲讽按 Hughes 令常开到变态真狠。

真缺陷与修复：
1. 实体/注入/边缘/Unicode 句点身份第二账本：`alice&ampbob`/`alice&copybob`/`alice;bob`/`alice|bob`/`alice,bob`/`.alice`/`alice..bob`/`[alice]`/`alice。bob` 照作 Space 与模型身份与裸名并存。现拒绝；space1/café-space/llama3:8b/AT&T/meta-llama/Llama-3 保留。
2. Unicode 空白包裹读真身份：NBSP/表意空格包裹的 Space/模型被全 strip 读真。现只剥 OWS、Unicode 包裹拒绝；`GLOBAL_LEGACY` 大小写影子现折叠 global_legacy 一份。
3. params 超安全整数与编号敏感键照骑：`9007199254740993`（含嵌套）跨 JS sidecar 读回变数，`jwt0`/`apikey2`/`database_url2` 照骑。现丢弃，token_count 保留；编号判定扩到 log 权威全部敏感段/拼合词。
4. 垃圾前缀藏真行：2000 条 secret 值 params / 列表 secret 行吃光原始帽，真条目永不入集。现有界宽扫 10000、收集判定项至帽 1000。
5. 负金额造假：负 cost 读未封顶 ratio -0.5 且完整，负 actual savings 读 priced，bool actual 照算。现 capped fail-closed / unknown_price。

验证：守卫 `tests/test_billing_check_f_20261228.py` 先红 5 后绿 5；窄回归 billing a–f+metering a/b/c+savings a/b+log a/b/c 72 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：实体/注入/边缘 Space 与模型身份、Unicode 空白包裹今后拒绝，编号敏感 params 键今后丢弃。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
