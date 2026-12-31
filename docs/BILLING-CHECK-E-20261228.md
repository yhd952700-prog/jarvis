# BILLING-CHECK-E 2026-12-28

范围：账单残留新形状；billing a/b/c/d、usage/cost/budget/metering 已判定面未重做。探针只临时目录先实证。判定仍归唯一权威 `src/common/billing_value.py`，命名空间/编码/影子委托 principal/grant/org 权威，不另立副本。

真缺陷与修复：
1. Space 第二身份：`agent:alice`/`human/alice`/`agent.alice`/`CON`/`con.txt`/`alice:ads`/`alice::$DATA`/`alice%3aads`/`%61lice`/尾点/斜杠照骑与裸 Space 并存。现拒绝；space1/café-space/global_legacy/console 保留。
2. 影子文本：PUA/未分配/行首组合标记照骑 refusal/params。现拒绝；café 保留。
3. 影子重复：params `a`/`A` 两份、未知模型 `GPT-5`/`gpt-5` 两份。现首写胜一份。
4. 非有限造假：NaN/inf savings 读 priced、NaN cap 读未封顶且完整。现 unknown_price / capped fail-closed。

验证：守卫 `tests/test_billing_check_e_20261228.py` 先红 4 后绿 4；窄回归 billing a–e+metering a/b/c+savings a/b 50 passed（扩 sparse sidecar 后；`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：命名空间/别名/编码 Space 今后拒绝（读面回落 global_legacy 或拒写，视调用面）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
