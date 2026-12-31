# CONNECT-CHECK-B 2026-12-27

范围：连接应用残留面 gateway/connect_apps + connect_apps
authorize/health/credential/grants/incidents/ownership/revoke；
connect-check 首批、integration a/b/c 已判定面不重做。
探针只临时目录先实证。

真缺陷与修复（判定扩唯一权威 src/common/integration_value.py）：
1. permission_center 裁定 allowed/requires_approval="false"
   真值过门、reason secret 骑行、consume="false" 崩；
   现 permission_verdict_or_none exact bool、approval_request_out
   白名单、pending 行判定封顶、消费异常 fail-closed。
2. health probe ("false",secret,secret) 读 ok 升 connected、
   secret 进 detail/kind/DB；现 probe_result_or_none exact bool
   脱敏，probe 异常降级，过期损坏不再本地放行。
3. credential 重复键 JSON 换 access_token、容器 token str()
   repr 当令牌；现 credential_doc_or_none 严格解析、令牌
   exact 判定，坏材料拒绝。
4. ownership 容器 space repr 落库、actor secret；space/tool
   grants 与 incidents/audit 篡改行 secret 原样回、无界；
   ack/resolve bool/容器 id 与容器 actor 崩。现判定呈现
   封顶 1000、incident_id exact、actor 判定、_open_incident
   kind/detail 脱敏。
5. _account_for_service 篡改 grant enabled='false'/
   max_access=banana 照 scoped 跨 Space 可见；现
   stored_enabled + enum 判定。
6. revoke actor/fingerprint/generation/pending 无界、
   revoke-with-provider 篡改 revoke_url 非 https 照发令牌、
   transport 状态垃圾照读；现判定。
7. 网关 _err secret 回吐、subtree 裸串逐字拆、
   is_root="false" 扩可见、activepieces probe 假值读可用、
   upstream probe 重复键换 token/容器 token/假值 verdict
   读 ok、oauth 回调字段原样回、test-field space 容器
   repr 判定；现 context_owners/principal/true_flag 判定、
   错误脱敏、探活严格。

验证：守卫 tests/test_connect_check_b_20261227.py 先红 4
后绿 4；窄回归守卫+integration b/c+connect_apps_backend
25 passed（--noconftest 高载标注，补 sidecar 稀疏检出后
3 例环境红转绿，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。
残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号/真上游。
