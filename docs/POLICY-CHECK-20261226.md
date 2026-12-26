# POLICY-CHECK 20261226 政策判定面核查

唯一形状权威 `src/common/policy_value.py`（true_bool/strict_bool/
strict_int/wire_int/text_or_empty/str_entries/claim_set）。政策是否
放行仍归各面既有权威（TS 核、broker 管线），本批只修形状判定。

真缺陷与修复：
1. 自升级 policy.json `auto_upgrade_enabled:"false"` bool() 读成开
   自动升级；require_boss_approval 同类；int 垃圾崩裸 ValueError、
   bool 当整数、package_refusal.lock_files 字符串冒充清单、顶层
   非对象崩。现严格判定，垃圾一律 PolicyError fail-closed。
2. env passthrough 传裸字符串逐字登记（"FOO_BAR" 登记 F/O/_…）；
   injected None 注入字面 "None"；scrub 裸字符串逐字。现裸字符串
   一条、只注入真字符串值。
3. 网关 admin 声称 `_claim_set` dict 键冒充 claim（{"admin":1} 放
   行声称面）、裸字符串逐字拆、非字符串 str() 化。现只认字符串
   序列。
4. 成员政策 target_exists bool() 读（"false" 冒充存在）、
   principal/role str() 化 repr、裁定 status int() 崩。现只认真
   True、非字符串读空、status 有界否则 403。
5. sandbox binds/allowed_roots 裸字符串逐字拆、非字符串 str() 化
   成 repr 路径、mount read_only bool() 读。现裸字符串一条、只
   收字符串、只有真 False 才 rw。
6. 邮箱 allowed_domains 裸字符串逐字拆成单字域名。现一条。
7. 预算政策 is_active/hard_stop/notify "false" 构造接受且 payload
   bool() 送 TS 为开；评估读面 bool() 同类。现构造拒绝非 bool、
   读面只有真 True。

已查未重做：host_command 三政策（deny/capability/full-authority
判定在 broker 管线）、rule-check 纠正/邮件规则、owner/principal。
残留：存量坏 policy.json 须主人改真 bool（fail-closed 不自动修）；
budget 评估 int 面仍 int()（TS 裁定形状，垃圾崩不放行）。
