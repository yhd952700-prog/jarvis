# RBAC 核查 2026-12-26

范围：RBAC 面本体判定——SecurityEngine scope 天花板/ABAC
条件/组合裁定/审计统计、Casbin Space 判定、ORM RBAC
角色/权限读取。已查安全未重做：RBAC 角色授予形状
（grant-check）、成员行判定（member-check-b）、主体名
（principal_names）、权限中心（permission-check）。

## 真缺陷与修复

新唯一权威 `src/common/rbac_value.py`（有序 scope 层级、
ABAC 条件判定、Casbin 必需角色/词表判定；身份委托
grant_value）。探针先实证。

1. **scope 层级表哈希乱序**：`_SCOPE_LEVEL` 由枚举
   frozenset 建表，L0-L7 顺序每进程随机——天花板 L1
   的主体可被放行 L7、被拒 L0。现有序元组唯一权威，
   存量垃圾天花板读拒绝。
2. **ABAC 绕过暂停与天花板**：`check_abac` 不查引擎
   生命周期、不查 scope 天花板，暂停中仍 ALLOW、组合
   裁定读 DEFER。现与 RBAC 同门。
3. **缺失属性满足条件**：属性缺失时 eq None、ne 任意
   均真；bool 读 1、list repr 参与大小比较。现缺失/
   垃圾证据永不满足，bool 只等 bool，排序只数对数、
   字对字；属性值只认有界标量，列表只许 in_set 期望侧；
   ABAC 规则条件值写面判定，请求属性受保护键大小写/
   空白变体同拦。
4. **垃圾输入崩/骑行**：list permission 崩组合裁定，
   list principal/scope 骑行进结果与审计，audit_trail
   字符串 since 崩、存量字符串角色集 revoke 子串命中
   后崩、stats 把 enabled="false" 计为启用。现全判定：
   裁定读 deny 且字段为文字，审计过滤垃圾读空、返回
   副本、日志封顶 10000，stats 只认真 True。
5. **Casbin 必需角色放宽 + 缓存指纹缺词表**：必需
   角色全未知时退化为任意成员放行；Enforcer 缓存
   指纹不含角色词表，受限词表复用全词表缓存放行；
   list space_id 崩；membership_allow="false" 真值
   返回。现必需角色指定即须全在词表、指纹含词表、
   垃圾形状读 False、直判只认真 True。
6. **ORM 已删/停用仍授予**：`get_user_roles` 不滤
   已删角色与停用/已删用户，`get_role_permissions`
   不滤已删角色。现只认 canonical 布尔行，坏 id 读空。

## 登记残留

- 存量坏行读面拒绝不回写清洗（删数据待 Hughes 批）。
- ORM 通用 Repository 写面（mass assignment）归
  storage 面，未在本批重做。
- SecurityPrincipal/RBACRule 直构形状靠读面判定兜底。

## 验证

守卫 `tests/test_rbac_check_20261226.py` 先红（权威
缺失）后绿 7；回归见 journal（`--noconftest` 主机
高载如实标注，终态以 CI 为准）。
CI 终态、全量 conftest、常驻旧树未验。
