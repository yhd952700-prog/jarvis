# SCOPE-CHECK 2026-12-27
范围：admin-scope 拒绝闩 + terminal require_scope + runtime_scope 篡改形状残留；session-check-d/terminal 已判定面未重做，探针先实证。
判定唯一权威 `src/common/scope_value.py`（route/status/message/expiry/闩表），runtime 判定委托 session_value。
真缺陷：route 不可哈希崩/巨型 secret 闩留存、篡改 expiry 崩/inf 永闩/淘汰崩、status 403.0 冒充、恶意 property 崩回吐、request 非 callable/非 awaitable 崩、terminal 垃圾 space repr 骑错误、tampered Scope 容器 space 与 "false" can_administer 读真。
修复：全判定 fail-closed，垃圾不闩不回吐不崩；bound-but-tampered resolve 读 None 不回落 explicit。
验证：守卫先红 7 后绿 7；回归 runtime_scope_core+守卫 15 passed/2 红为稀疏树缺 sidecar 既有环境（--noconftest 高载标注）；admin 3 passed；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
