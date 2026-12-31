# ADMIN-CHECK 2026-12-27
范围：Owner 白名单管理面 net_guard validate/load/expiry/is_trusted + net_guard_admin 保存面残留；owner-check-c/scope-check/allowlist-check 已判定面未重做，探针先实证。
判定唯一权威 `src/common/admin_value.py`（host 文本/主机名形状/label-reason 有界单行/extra 名单容器/版本）。
真缺陷：extra_hosts 裸串逐字拆、单字 host 假可信；容器 host/extra 项崩；label/reason 十万字与换行照收骑文件审计；host 标签>63/总长>253/数字 TLD 照收；过期解析只捕 ValueError、sidecar 不可用崩端点、已过期条目加为假成功；_entry_expired 非 dict 崩；存量重复条目多份、version="false"/True 照收、非 UTF-8 与容器 path 崩、无界读；保存 principal 容器骑 payload。
修复：全判定 fail-closed，垃圾不放行不回吐不崩；重复首条胜；版本只认真整数 1；文件封顶 1MiB。
验证：守卫先红 6 后绿 6；回归 admin+scope 13 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
