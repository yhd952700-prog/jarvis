# POLICY-CHECK-B 20261226 策略核查续

判定扩入既有唯一权威 `src/common/policy_value.py`
（single_line_text/bounded_value_ok/finite_number）。
policy-check 已覆盖 policy_value 形状面、abac/rbac/grant 已覆盖
ABAC/RBAC/授予本体，本批查其余 policy 面：policy kernel
生命周期/集合/审计形状、enforcement 开关形状、retention
policy/config verdict 形状。探针先实证。

真缺陷与修复：
1. **policy set 快照陈旧**：规则注销后集合仍 ALLOW（全局已
   DENY）。现集合按 rule_ids 解析当前注册表，get 时刷新快照，
   注销/禁用即时生效。
2. **agent.verified 冒充**：actor 缺席/垃圾时 agent.verified
   不重算，`{"agent":{"verified":true}}` 满足 verified 规则。
   现 actor/agent 各自重算，垃圾 party 读空。
3. **裁定/effect 形状**：`decision="allow"` 字符串因 str Enum
   相等读 is_allowed；DENY 规则默认 effect=ALLOW、显式矛盾
   effect 照注册。现 is_allowed/is_denied 只认枚举本体，
   effect 由 action 派生、矛盾拒绝注册。
4. **规则值无界**：20 万条 IN 列表 + 10 万字 metadata 照
   注册（每次拷贝放大）。现 condition value/metadata 有界
   JSON 形状判定；created/updated 须真 datetime。
5. **列表旗标/上下文别名/审计形状**：`enabled_only="false"`
   列出禁用规则；decision.context 浅拷贝可被调用方事后改写；
   审计 name/type/principal 换行伪造、risk_level 巨值骑行、
   verified=1 读已核验、register source 列表骑行。现只有真
   False 列禁用、上下文深拷贝、审计单行有界、verified 只认
   真 True、source 单行判定。
6. **enforcement 垃圾崩**：parse_spec(list/int) AttributeError、
   is_enforced(list) TypeError。现非字符串 spec 抛文档化
   ValueError、非字符串 action 读 False、describe spec 有界回显。
7. **retention verdict 形状**：deletable_target="false" bool()
   读可删、bogus action/巨 rationale 骑行、垃圾 meta/config
   在 fail-closed 路径崩；config verdict delete_after_days=
   "false"/-5、bogus mode 崩/repr。现 verdict/input 全判定，
   垃圾一律 keep/NO_DELETE fail-closed，deletable 只认真 True
   且只随 delete_derivative。

残留：存量坏行不回写（删数据待 Hughes 批）；空 conditions
全匹配既有契约；define_policy_rule 重复 id 返回既有规则
既有契约未动。
未验：CI 终态、全量 conftest、常驻旧树未含、真 TS core
verdict 形状以守卫 mock 为准。
