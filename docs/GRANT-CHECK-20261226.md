# 授予核查 2026-12-26

范围：授予面本体判定——连接应用 L2 Space 授权 / L3 员工
工具授权 / 可见员工名单 / 三级 authorize 裁定、RBAC 角色
授予与 ABAC 规则、GDPR 同意授予。已查安全未重做：
capability 主权/导出授予（capability-check）、权限中心
grants（permission-check）、host-command 授予（shell-check）、
identity 权限授予（identity-check）、成员授予判定
（policy-check TS 核）、预算释放（budget-check）。

## 真缺陷与修复

新唯一权威 `src/common/grant_value.py`（token/枚举/旗标
判定委托 `capability_value`）：真旗标、存量启用只认
canonical 1/True、单行身份（strip 归一）、身份集（裸串是
一个）、同意 scope 集、有限同意寿命。探针先实证。

1. **可见员工裸串逐字授予**：`set_visible_bots(aid,
   "alice")` 把 a/l/i/c/e 五个单字员工各授 `*` 工具
   read/allow，员工 "a" 真能 authorize 通过。现裸串是一个
   员工，名单先全判后动表（坏名单零删除、旧授予保留），
   封顶 1000。
2. **假值旗标开闸**：`set_space_grant(enabled="false")`
   真值启用授权；`authorize(is_root="false")` 绕过账号
   owner 检查放行他人；`create_approval`/
   `require_permission_center` 假值同病；
   `set_disabled(disabled="false")` 真停用。现写面旗标
   须真 bool，裁定面只认真 True。
3. **身份形状崩/repr/错位**：list agent_id 绑参崩
   sqlite；带空白 `" agent-a "` 存成另一身份、裁定永不
   命中；list actor 崩审计。现身份 strip 归一单行判定，
   坏形状写面拒绝零写入、读面读空、裁定面拒绝不崩。
4. **存量垃圾授予行放行**：`enabled='false'` 文本行
   `bool()` 读启用、`max_access='bogus'` 读可读、
   tool grant `access/policy='bogus'` 策略非 deny 即
   放行。现存量启用只认 1/True，max_access/access/
   policy 词表外一律拒绝；列表面同口径清洗。
5. **RBAC 授予半成品/子串匹配**：`grant_rbac_role`
   角色传字符串在已入表后 `.value` 崩（半授予）；
   list/空 principal 崩或入表；`set_principal_roles`
   裸串 `"administrator"` 被 `RBACRole.ADMIN in ...`
   子串命中授予。现主体/角色/理由先判定后入表，角色
   只认真枚举成员，角色集只收枚举集，存量规则
   enabled/role/operator 形状清洗，check 垃圾主体读
   DENY 不崩，`human_override` 只认真 True。
6. **同意 scope 子串授予**：`grant_consent(scope=
   "marketing")` 存裸串，`has_consent(scope="mark")`
   子串命中读有同意；`expires_in` 字符串崩、负数照收；
   list user 崩、空 purpose 照授。现 scope 裸串是一个
   scope、成员精确匹配，寿命有限正数，主体/目的/
   method/version 判定，历史封顶，读面垃圾读无同意。

## 登记残留

- 存量坏授予行读面拒绝不回写清洗（删数据待 Hughes 批）。
- 连接账号 CRUD 本体形状归 connect-apps 既有面，未在本批
  重做；网关 bool 字段 pydantic 已拒 `"false"` 形，服务层
  判定为纵深。

## 验证

守卫 `tests/test_grant_check_20261226.py` 先红（权威缺失）
后绿 6；回归见 journal（`--noconftest` 主机高载如实标注，
终态以 CI 为准）。
CI 终态、全量 conftest、常驻旧树未验。

## 续批 b 2026-12-27（授权残留面）

范围：授予本体已查不重做；查残留面——导出授权 scope 错误、
主权授予 ttl/撤销 id 错误、治理工具授予拒绝审计、活身份
grant/revoke reason、etcd 租约授予 TTL/ID、桌面白名单拒绝。
探针先实证。判定扩唯一权威 `grant_value`
（grant_reason/lease_grant_ttl/lease_grant_id，TTL 委托
expiry_value）。

真缺陷与修复：
1. 错误回吐垃圾：导出 `scope_type` 容器、主权 `ttl_seconds`
   容器、撤销未知 grant_id 容器以 repr 进 ValueError/KeyError
   （含敏感字段）。现错误文案中性不回吐。
2. 治理 `grant_tool` 非机主拒绝审计 details 带原始容器
   bot_key/tool。现判定后入审计，垃圾读空。
3. 活身份 `grant_permission`/`revoke_permission` 的 reason
   容器照收、授予真生效且容器进审计记录。现 reason 判定，
   垃圾拒绝不授予/不撤销。
4. etcd `grant_ttl`：容器/NaN/inf TTL 裸崩，bool/字符串/
   负数/天文 TTL 强转成活租约（`max(1,int(-5))` 授 1 秒）；
   网关回 ID 负数/零/浮点/bool 照收跟踪、容器/垃圾裸崩。
   现 TTL/ID 全判定，垃圾读 CoordinationUnavailableError
   fail-closed、不跟踪。
5. 桌面白名单：容器 bot_key 以 repr 进拒绝错误且 str() 化
   查白名单，白名单回 `"false"` 真值放行。现 bot_key 判定、
   只认真 True、错误中性。

验证：守卫 `tests/test_grant_check_b_20261227.py` 先红 7
后绿 7；回归 grant+governance+sovereignty 40、etcd 27+2skip、
desktop+identity 20（`--noconftest`，AUDIT_DB_PATH 临时库，
高载标注，终态以 CI 为准）；ruff F,E9 净。
存量坏行不回写（删数据待 Hughes 批）；真 etcd/真账号未验。

## 续批 c 2026-12-27（授权残留面）

范围：授予本体/续批 b 已查不重做；查残留面——桌面本机免密
同意、HIPAA PHI 授权/撤销/访问判定、GDPR 同意篡改行。
探针先实证。判定扩唯一权威 `grant_value`
（consent_flag/stored_grant_ids）。

真缺陷与修复：
1. **假同意**：`record_consent("false"/容器/1)` 真值落盘
   `granted`，凭据保存门随之放行。现只认真 bool，垃圾拒绝
   零写入；桌面调用方只认真 True。
2. **HIPAA 授权骑行/子串授予/崩**：容器 user 进
   authorized_users、容器 phi/user 未哈希崩、存量裸串
   authorized_users 让 "doc" 子串命中 "doctor1" 放行、
   revoke 裸串崩、容器 patient/creator 照建记录、容器
   access 日志骑行且 `authorized="false"` 照记。现身份/
   枚举/旗标全判定，裸串是一个用户，日志垃圾清
   空/拒绝，篡改日志行跳过、limit 判定。
3. **GDPR 篡改行毒化**：同意历史混入容器/裸串行让
   has/withdraw/active/expired 整表崩、history 原样返回
   垃圾行、垃圾撤回理由照撤、篡改 metadata 骑行。现行
   清洗（只认 ConsentRecord），垃圾理由拒绝不撤，
   metadata 清洗去 secret 键，裸串历史读无同意且
   grant 拒绝写入。

验证：守卫 `tests/test_grant_check_c_20261227.py` 先红 6
后绿 6；grant 三批 19、桌面 auto-login 23+1skip、
security-compliance Hipaa/Consent/Gdpr 子集 20
（`--noconftest`，AUDIT_DB_PATH 临时库，高载标注，终态
以 CI 为准）；ruff F,E9 净。
存量坏行只清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删）；真 Windows/真账号未验。
