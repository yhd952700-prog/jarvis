# ROLE-CHECK-C 2026-12-28 角色残留核查登记

范围：角色残留 PUA/未分配影子、分隔/驼峰键变体、evil
子类形状。role 首批/b（影子分裂/影子键/evil/无界/
SpaceContext/member_policy）已判定面未重做。探针只临时
目录先实证全中。判定仍归唯一权威
`src/common/role_value.py` + `src/company_space/roles.py`，
影子字形剥离委托 `principal_names.strip_shadow_glyphs`
唯一权威，不另立副本。24 家对手嘲讽按 Hughes 令一直开
到他们嘲我们变态真狠，本批还账点：角色换个私用字形/
键换个分隔符就成第二身份。

## 真缺陷与修复
1. **PUA/未分配影子角色分裂**：`chief`+私用区/未分配
   字形读无效——影子 chief 对交接降级不可见、双 chief
   并存；`owner` 同形拼写在 required_roles 里拒绝真
   owner。现 Co/Cn 字形剥离后读真角色（只判不改存量
   文本）；纯影子字形、命名空间拼写仍无效。身份/文本
   面仍拒绝这些字形，不受影响。
2. **分隔/驼峰/PUA 键变体绕过**：`collaboration-role`/
   `collaboration.role`/`collaborationRole`/带 PUA 后缀的
   member 键被忽略，旧 is_chief 旗标授予 chief；变体
   identity/advanced_config 键读不到真角色。现已知身份
   键的分隔/驼峰/PUA 拼写同判，规范+变体重复键冲突
   fail-closed；未知键保持折叠拼写，不误撞。
3. **evil 子类编造角色**：file 面 evil str strip 钩子把
   viewer 读成可写 member；团队工具面 evil strip/lower
   钩子编造 coder 角色拿工具子集。现 exact str 有界
   判定，影子拼写折叠读真角色，钩子不跑。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。部署注意：PUA/
未分配影子角色今后读真角色，变体键与规范键同判。如实
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。验证见 journal（守卫先红 3 后绿 3、窄回归
32 passed `--noconftest` 高载标注，终态以 CI 为准）。
