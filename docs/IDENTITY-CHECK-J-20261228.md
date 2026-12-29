# IDENTITY-CHECK-J 20261228
身份残留新形状；a-i 已判定面未重做，探针只临时目录假值先实证。判定仍归唯一权威
`src/common/identity_value.py`（变体委托 catalog、overlay/命名空间委托 principal、
同义词 secret 委托 compliance+privacy、PII 委托 redaction，不另立副本）。
24 家嘲讽常开到变态真狠。

真缺陷与修复：
1. 变体标点/包裹/overlay 第二身份：alice•bob、agent∶alice、alice⁄bob、[alice]、
   «alice»、alice•、a̶lice 照作 identity/display/permission 与裸名并存。现拒绝；
   alice.bob/mary-ann/café/AT&T/Doe, Jane（display）保留。
2. 同义词命名空间：subject:/login:/chief:/human•/agent: 身份照骑。现拒绝
   （权限面除外，role:admin 真权限保留）。
3. 同义词 secret：magic_link/invite_code/reset_code/magic-link/verification_code
   照骑 identity/display/permission/metadata/fingerprint。现拒绝；
   password manager、token count is 3 保留。
4. 变体权限与键：read•all/[read:all]/read:all•、metadata/plain [name]/name•
   影子键照骑。现拒绝。
5. PII 标注 metadata 值（身份证号…）照存。现委托 pii_violations 拒绝。
6. 包裹 scope 幻影：[L1]/«L1»/L1。读 None。现读真 L1。

验证：守卫 tests/test_identity_check_j_20261228.py 先红 6 后绿 6；窄回归
identity 全批 47 passed/3 红（2 红 role:admin 配套修后绿、1 红 sidecar 稀疏基线），
--noconftest 高载标注终态以 CI 为准；ruff F,E9 净；premerge 不在稀疏树未跑如实；
tests 零删除。残留：存量坏行不回写不删（Hughes 已批删须备份+清单+CI 绿轮）。
部署：上述拼写今后拒绝，包裹 scope 今后读真。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号 SSO。
