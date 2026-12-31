# PERMISSION-CHECK 2026-12-26 权限核查

范围：权限中心本体判定面——八大类 grants、global/per-employee
绑定、一键全部开放确认/撤销/暂停、审批独立轴 rules/tier、
聊天审批卡创建/决定/消费/claim、存量坏行、网关写面。
identity permissions/scope 归 identity-check，decider/approvers
归 owner-check，principal 归 principal-check，政策形状归
policy-check，保留边界判定归 reserved_boundary，不重做。
已查安全未重做：保留边界/敏感类恒须审批（evaluate 前置）、
unconnected 不伪装授权、template 引用删除守卫、claim
at-most-once/租约对账、参数指纹绑定、expires_at fail-closed。

## 真缺陷与修复（新唯一权威 src/common/permission_value.py）

1. **假值旗标授予/批准/绕过 Hughes**：`grant_all(
   confirm="false")` 真值读成已确认、全开生效；
   `decide_approval_request(approve="false",
   decided_by="mallory", approver_authorized="false")`
   直接 approved——假值旗标同时绕过 Hughes-only 审批人检查；
   `set_paused("false")` 暂停而非恢复；availability
   `{"filesystem": "false"}` 读成已连接可用；agent_exists
   回调 `"false"` 读成员工存在。现 flag_or_none 只认真
   bool：confirm 非真 True 只回预览不生效，approve 非
   bool 拒绝，approver_authorized 只认真 True，paused/
   is_template 非 bool 拒绝，availability/agent_exists
   只认 canonical True。网关 confirm/is_template/
   create_request 改 StrictBool（`confirm: 1` 不再算确认）。
2. **裸字符串 agent_ids 逐字拆跨员工**：
   `list_agent_permissions("alice")` 拆成 {a,l,i,c,e}，
   列出员工 "a"、alice 本人反而不在。现裸串是一个 id，
   集合只收合法字符串 id。claim_ids 同口径（裸串一个
   claim，不逐字 release/finalize）。
3. **重复归一规则降级 deny**：`{"delete": "deny",
   "DELETE": "auto"}` 后写覆盖，deny 静默变 auto。
   现写面重复归一键保留更严者（deny > ask > auto）；
   规则操作名判定（非字符串/换行/超界拒绝，不再
   str() 化成 "123"/repr 规则）。
4. **存量 deny 大小写漂移丢失**：存量 rules
   `{"Delete": "DENY"}` 与 evaluate 查 "delete" 永不
   命中，auto_all 下删除免批放行。现存量读面
   rules_or_empty 归一键/决定、重复键更严、保留/敏感
   auto 丢弃、垃圾条目忽略；global/policy/binding
   三面同走。存量 mode/tier 垃圾读 ask_risky/未设档，
   不锁死后续更新。
5. **存量坏 grants/rules 崩判定面**：global grants 未知
   类别/列表形状让 get_global_default/evaluate/
   configuration_state 抛错；profile grants 字符串
   acts 崩 list_profiles；binding grants 坏形状崩
   get_agent_permission。现 grants_or_empty 存量清洗：
   只认已知类别/动作与精确 "granted"，其余 denied，
   判定面永不崩、永不 fail-open。store 行读同口径
   （grants/rules/detail 非 dict 读空，paused/reserved/
   is_template 只认 canonical 1/True，存量 `'false'`
   文本不再读成已暂停/已保留/模板）。
6. **模板/策略/审批卡文本无判定**：create_profile
   name=list 崩 AttributeError、update name="" 落盘、
   description list 崩绑参、is_template="false" 落
   模板；审批卡 title list 崩绑参、空/换行/超长标题、
   category/action 垃圾原样落盘、session/resource/
   space list 崩或 str() 化成 repr Space。现 name
   单行 ≤128、description ≤2000、title 单行 ≤1000、
   detail ≤5000、category/action token 判定（匹配键，
   vault/use 合法内部对不误杀）、id/token
   判定，非法拒绝不落半行。evaluate category/action
   list 此前 TypeError unhashable，现 ValidationError；
   operation/resource/session/title/create_request
   同判定。
7. **store id/limit 形状崩**：get_profile/delete/
   get_request 等 list id 崩 ProgrammingError，
   list_audit limit 字符串崩比较、agent_id list 崩
   绑参。现坏 id 读缺失/False/0，坏过滤读空集（不
   退回全表），limit clamped_limit 只认真 int 钳制。
   consume/claim 绑定形状垃圾读 None 不匹配不崩；
   purge 保留参数只认真数（bool 排除），垃圾在删行
   前 ValueError。
8. **actor str() 化**：actor=list 进审计成 repr 身份。
   现 actor_or_none 单行判定，坏值读 system 并标注
   actor_source，不冒充真人。

## 验证

新测 tests/test_permission_check_20261226.py 先红（权威
缺失）后绿 9；回归 permission_center+expires+guard
（guard 分类补 IDENTITY-CHECK 既有漂移、本批文档落盘
后绿）；--noconftest 主机高载如实标注，终态以 CI 为准。

登记残留：存量坏行读面清洗不回写（坏 grants/rules/
paused 文本行须主人改绑或删，删数据待 Hughes 批）；
operation 名只判形状不判词表（保留扫描仍归
reserved_boundary）；args 非 dict 指纹绑定口径不变。

如实未验：CI 终态、全量 conftest、常驻旧树未含修复、
真模型/真渠道。
