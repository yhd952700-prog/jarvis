# TALLY-CHECK 20261227
范围：清点残留面——Shopify inventory levels/set/adjust、upgrade dataguard table inventory/verify/sqlite_tables；counter/count/metrics/plugin inventory/diagnostics inventory 已判定面未重做，探针先实证。
新唯一权威 src/common/tally_value.py。
真缺陷：busy_timeout 串注入/容器崩/NaN-bool-负照收；expected 裸串崩、垃圾表名骑行；paths 垃圾崩；Shopify 垃圾 id 裸串拆、NaN limit、负 available、disconnect="false" 直送 API。
修复：busy_timeout 真 int 钳 [0,60000] 垃圾默认 5000；paths/expected/table 名判定 fail-closed 不回吐；inventory id/limit/available/adjustment/flag 判定，垃圾 ValueError 零 API 调用（set/adjust 审批门仍先行 fail-closed）。
验证：守卫先红 5 后绿 5；回归 upgrade_data_guard+守卫 13 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行只清洗不回写（删数据待 Hughes 批）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 Shopify 账号。
