# QUOTA-CHECK-B 20261227
配额残留核查（首批 20261226 被拦未审计；limit a-d 已判定 owner/purpose/rate 未重做）。
判定归唯一权威 `src/common/limit_value.py` 新增 judged_quota_cost /
judged_allocation_id / judged_quota_expiry，资源核委托不另立副本。
真缺陷：释放错配 owner/scope/type 照放、超 allocation 额释放他人 reserve；
过期 allocation 照 reserve/commit；commit 字符串桶崩、evil str id 钩子；
父配额不足不跳级；env 成本配额 1e308 等于无限（上限 1e9，预算权威先例）；
enforce_limits 不报 reserved 超限。
守卫 tests/test_quota_check_b_20261227.py 先红 5 后绿 6（稀疏树无 sidecar，
money 权威以同语义桩注入，标注）；窄回归 limit b+d 抽临时目录 9 passed
--noconftest 高载标注，终态以 CI 为准。存量坏行不回写不删。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
