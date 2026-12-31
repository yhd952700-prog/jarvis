# ROLE-CHECK-E 2026-12-28

角色残留新形状（接管停线 role-d；role 首批/b/c、viewer/member/invite 已判定不重做）。判定仍归唯一权威 `src/common/role_value.py` + `src/company_space/roles.py`（解码委托 `protocol_value.decoded_identity_text`），审批可见面委托 `member_value.required_roles_or_none`，不另立副本。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. 编码角色词第二身份：`ch&#105;ef`/`ch%69ef`/`own&#101;r` 读无效，影子拼写却折真词——编码 chief 对降级不可见双 chief、编码 owner 被 required_roles/invite 拒。现解码后同判，裸 &/% 与未知词仍无效。
2. 编码身份键被忽略：`collaboration&#95;role=member` 旁 legacy is_chief 照授 chief。现编码键同键，exact+编码重复键冲突 fail-closed。
3. 审批可见面 raw 判定：`approval_space_visible` roles 只 strip/lower，影子/编码 owner 不命中 membership，evil/无界 iterable 照迭代。现委托 required_roles_or_none（裸字符串一角色、指定全无效/超帽/空拒绝不放宽），membership role 走 parse_space_role。

## 验证
守卫 `tests/test_role_check_e_20261228.py` 先红 3 后绿 3；窄回归 role e/c/b/sweep + space_roles_b04 19 passed（--noconftest 高载标注，终态以 CI 为准）；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：编码角色词/键今后读真角色。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
