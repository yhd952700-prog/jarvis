# IDENTITY-CHECK-E 20261228
范围：身份残留影子/evil 形状；identity 首批/b/c/d 已判定面未重做，探针只临时目录先实证。
判定仍归唯一权威 src/common/identity_value.py。
真缺陷与修复：
1. permission 全角/同形影子第二权限（grant/revoke/check 不一致）→ 影子拒绝，绝不折叠成真授权；café 保留。
2. identity_text/principals/display 全角第二身份、同形照骑 → NFKC 一身份，混排同形拒绝，café/中文/纯非拉丁保留。
3. metadata 影子重复键双骑、同形键、嵌套无界（10万项）/NaN 照落 → 规范键一身份冲突拒绝，值有界 JSON 判定，-0.0 归一。
4. fingerprint 全角第二指纹 → NFKC 一身份；issuer 私网/回环/同形 host/query 照骑 → 公开 host 才收；epoch -0.0 归一。
5. resolve_agent_ref 全角 jarvis/id/名不认、影子重复 id 误报歧义、evil dict 记录崩+secret 回吐 → 一身份解析，exact dict，evil 记录读空；identity_mapping _get 同式。
验证：守卫 tests/test_identity_check_e_20261228.py 先红5后绿5；窄回归 identity 五批+unify+converge2+principal-h 56 passed/4 红（stash 基线同红，sparse 缺 error_types，--noconftest 高载标注，CI 终态为准）；ruff F,E9 净；tests 零删除。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/SSO。
