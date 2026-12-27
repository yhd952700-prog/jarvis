# DISCOVERY-CHECK 20261226（模型发现核查）
provider-check B 已覆盖 discovery/config repr 形状，本批查未覆盖面，探针先实证：
1. base_url 带 userinfo/query/fragment 被 provider_value 唯一权威照收：凭据会骑进 endpoint 回显，query 破坏路径拼接且可带 secret。现一律拒绝，与网关保存路径同口径。
2. 上游返回两万条模型时 parse_items IPC 超限崩 SidecarUnavailable。现条目进 IPC 前封顶 1000。
守卫 tests/test_discovery_check_guards.py 先红 2 后绿 3；回归 provider+discovery 17 passed（--noconftest 高载标注，终态以 CI 为准）。
残留：存量已保存带 query 的 base_url 读面读作无（不回写删数据，待 Hughes 批）；真上游未验。
