# ROLE-CHECK-B 2026-12-27 角色残留核查登记

范围：角色残留影子/隐形/evil/无界/一致性形状。role-sweep
首批（chief/lead/member 规范化、observer 归一、显式角色压
is_chief 旗标、Space parse_space_role）已判定面未重做。
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/role_value.py` + `src/company_space/roles.py`
（影子折叠委托 `principal_names.shadow_fold_text` 唯一权威，
roles.py 只依赖该零 src 依赖模块）。

## 真缺陷与修复
1. **影子角色分裂**：`chief`+ZWSP/全角/同形/组合标记拼写
   读无效——影子 chief 对交接降级不可见、双 chief 并存；
   `owner` 影子拼写在 required_roles 里拒绝真 owner。
   现影子拼写读真角色（只判不改存量文本）；纯隐形、词内
   空格、垃圾 default 仍无效/不回吐，原始长度有界先判。
2. **影子键绕过**：identity 内影子 `collaboration_role`
   member 键被忽略，旧 is_chief 旗标授予 chief；影子
   identity/advanced_config 键读不到真角色。现规范键同判，
   规范重复键冲突 fail-closed（不授予、不读角色）。
3. **evil 钩子编造**：evil str 子类 strip/casefold 把
   member 读 chief；evil dict/identity get、evil 键 eq
   编造 chief，boom dict 崩判定。现 exact str/dict +
   exact 键视图，钩子不跑、不崩。
4. **required_roles 无界/evil 迭代**：任意 iterable 全量
   list() 扫描，evil/generator/dict 可编造。现 exact
   list/tuple/set/frozenset、超 64 条拒绝不截断放行
   （member-check-f 口径）、输出输入序去重（set 规范序）；指定但全
   无效仍 () 拒绝，不扩宽为任意成员。
5. **SpaceContext 不一致**：影子 required owner 拒绝真
   owner、垃圾 self role 的 has_role() 读任意成员。现
   两侧同规范化，垃圾 self/required 不匹配。
6. **member_policy 影子 existing owner**：全角/同形/
   组合标记 existing owner 原样进 TS 核读非 owner，绕
   既有 owner 守卫；未知 existing 同样放行成非 owner。
   现 actor/target/existing 同规范化进核，未知 existing
   fail-closed 拒绝。
7. **显式角色判定接线**：网关 payload/草稿确认/首位默认
   用 `not in (None,"")`/`str().strip()` 判显式，影子/
   容器/evil 形状口径分裂。现统一
   `collaboration_role_specified`/`config_role_specified`
   （空白未指定，纯隐形/容器/垃圾词已指定，绝不洗成
   首位 chief）；空白 payload 由 422 改未指定，与配置面
   空白默认口径一致。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号/TS 核
真机。验证见 journal（守卫先红后绿、窄回归
`--noconftest` 高载标注）。
