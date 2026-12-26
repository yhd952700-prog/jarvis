# ABAC-CHECK 20261226 ABAC 判定面核查

判定扩入既有唯一权威 `src/common/rbac_value.py`
（`abac_compare`/`precedence_or_none`）；安全核 ABAC 生命周期/天花板/
缺失属性/写面判定归 rbac/grant 两批，未重做。本批查策略核 ABAC
（PolicyCondition/PolicyRule/PolicyEngine）与安全核规则别名残留，
探针先实证。

真缺陷与修复：
1. 条件类型混淆：`1 == True`、`0 == False`、`1 in [True]`、
   `True > 0`、inf 比较全满足；缺失 `$ref` 满足 neq/not_in；
   not_in 对垃圾集合读 True；negate="false" 翻转、垃圾 operator
   加 negate 读 True。现严格判定，垃圾/缺失永不满足，negation
   不能复活垃圾。
2. contains 子串/键冒充：capabilities="admin" contains "min"
   满足能力规则（capability_required 失效）、dict 键、[1]
   contains True。现只认有界列表严格成员。
3. regex 崩/repr：非法 pattern 抛 re.error 崩评估、dict repr
   可匹配。现只认有界字符串 + 有界合法 pattern，非法 fail-closed。
4. 规则形状无判定：precedence="high" 崩排序、enabled="false"
   照样生效、垃圾 action 崩 traceability、list id 崩。现注册
   判定拒绝（审计 invalid_rule）、评估跳过存量垃圾（保护规则
   除外）、enabled 只认真 True、注册表封顶 10000。
5. 活别名改边界：get_rule("default_deny") 返回活对象，改
   action/precedence/conditions 即把默认拒绝变全放行；
   register 后改原对象、list_rules、policy set、决策规则列表、
   安全核 set_abac_rule 返回值同病。现全深拷贝，引擎只存副本。
6. 未知 policy_set 回落全规则（拼错集 id 拿全局 ALLOW 裁定）、
   unhashable set id 崩、垃圾 scope 读 not_applicable/崩、
   非 dict context 崩。现一律 DENY 并留 traceability。
7. 同 precedence ALLOW 先注册赢 DENY。现同级 DENY 赢，
   与注册顺序无关。
8. policy set 静默覆盖同 id、垃圾形状照收。现判定拒绝、
   重复 id 抛 ValueError、未知 rule id 仍跳过（既有契约）。

验证：守卫先红 7 后绿（见 journal）；policy 既有测配套一处
（get_policy_set 副本非别名）。

残留：空 conditions 规则仍全匹配（既有契约，注册本身是改边界
的特权动作）；regex 有界但无超时，病态 pattern 仍可慢（ReDoS
登记）；存量坏行不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树未含修复。
