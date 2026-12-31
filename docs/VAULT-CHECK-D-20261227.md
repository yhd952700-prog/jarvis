# VAULT-CHECK-D 20261227
残留面续批 gateway/vault 取用面（b/c/c2/transit/secret/credential 已判定未重做），探针只临时目录实证、守卫先红4后绿4。判定扩唯一权威 src/common/vault_value.py（vault_fields/vault_rows/vault_purpose/vault_actor/vault_effective_space）。
1. preflight fields 裸串逐字拆假 field_not_found、dict 字段 unhashable 崩。现裸串一个字段、垃圾整集 fail-closed。
2. 审批行垃圾崩 preflight/active、req space 容器 str() 比对。现 plain dict 行判定、space 归属判定，垃圾行跳过不匹配。
3. request container agent repr（含 secret）进审批/audit、container purpose 崩、十万字 purpose 进 detail、actor 容器 repr。现 agent 判定拒绝、purpose 有界500、actor 判定 fallback。
4. agent space 容器 repr、自报 space 容器 str() 进绑定。现 vault_id/effective 判定，垃圾拒绝 other_space。
5. consumed/claimed/claim 回包垃圾崩或假认领。现 plain dict+claim_id 判定，垃圾 fail-closed 不回明文。
6. password_strength 十万字无界、strength 请求无界。现 4096 封顶。
验证：守卫4绿；回归 vault b/c/c2/20261227+本批 32 passed，vault_runtime 6红 stash对照同红（稀疏树缺 sidecar 既有，--noconftest 高载标注，CI终态为准）；ruff F,E9。
残留：存量坏行不回写不删（Hughes已批删，须备份+清单+CI绿轮，本线未删）；真账号/真审批服务/Windows/CI终态/常驻旧树未验。
