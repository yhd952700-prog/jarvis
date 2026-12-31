# IDENTITY-CHECK-F 20261228
范围：身份残留保留/secret/围合标记/巨 int/issuer 数值 IP 形状；identity 首批/b/c/d/e 已判定面未重做，探针只临时目录先实证。
判定仍归唯一权威 src/common/identity_value.py（secret 形状委托 session_value/redaction 权威）。
真缺陷与修复：
1. 保留占位（null/none/undefined/n/a/global_legacy/__unassigned__）、role:/principal: 前缀、围合标记（U+20D0–U+20F0/Me）、secret 形文本照作 identity/display/principals/account-row/permission；café/中文/null corp/role:admin 权限保留。
2. metadata 保留/围合/secret 键与 secret/bidi-format 值照落照回 → 整份拒绝。
3. identity_epoch/timeout 巨 int（10**400）float() OverflowError 崩面 → 拒绝/默认。
4. issuer 数值 IP 第二拼写（0x7f000001/2130706433/0177.0.0.1 = 127.0.0.1）照作公开 host、百分号 host、畸形标签照骑 → 拒绝；大小写/尾点/默认端口折规范一身份，IDNA 规范化。
5. fingerprint joiner 拆分 PRIVATE KEY、secret 形、围合标记照骑 → 拒绝；plain_identity_mapping 影子重复键/万字键照骑 → 拒绝。
验证：守卫 tests/test_identity_check_f_20261228.py 先红5后绿5；窄回归 identity 六批+unify+converge2 56 passed/4 红（sparse 缺 error_types，与 e 批基线同红，--noconftest 高载标注，CI 终态为准）；ruff F,E9 净；tests 零删除。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：保留/secret/围合身份今后拒绝，issuer 规范化存储。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/SSO。
