# DELEGATE-CHECK 20261226

委派残留面核查。准入判定 TS 核与 chain-check id/链/暂停面未重做。

新唯一权威 `src/common/delegate_value.py`（通用判定委托
chain_value/upgrade_value/sanitize_value）。

真缺陷与修复：
1. DelegationRecord 直构容器 id/裸串链/banana 状态/NaN 时间照存，
   现直构同判定、缺归属/坏状态/坏时间 ValueError。
2. finish recent 表用原始 delegation_id 作键，带空白 id 归属查不到；
   现用判定后 record id。list space 容器判定后过滤。
3. a2b delegate_subtask 容器/隐形/超长标题与容器 id str() repr
   进审批，现判定拒绝/封顶，空归属拒绝，存量坏行不崩 status。
4. delegate_to_team 容器 role/task 崩、approval_required="false"
   真值读、plan/danger 容器 repr、kwargs 敏感键骑行面；
   现判定、只取 member_role/text。
5. team dispatch 容器 role/task、步数负/bool/巨值、超时 NaN、
   危险种类容器照收；现显性拒绝（步数 1–10000、超时 1–600）。

验证：守卫 5 passed，delegation_registry 回归合计 15 passed
（--noconftest 高载标注，CI 终态）。如实未验：CI 终态、全量
conftest、常驻旧树、真账号派活。存量坏行不回写（删数据待批）。

## 续批 b（20261227）
残留面：network_gateway.delegate、ai_management TeamDelegateRequest、
config_consumption assert_delegate_allowed。判定扩唯一权威
delegate_value（judged_principal/action/capabilities/trust/params/space_id）。

真缺陷与修复：
1. 容器 space_id 双方 str() 相等假同 Space 放行跨 Space 派活；
   现判定 space，垃圾读空 fail-closed。容器 owner/bot id 崩/repr
   查，现判定拒绝，非 dict bot 行读不存在。
2. registered="false" 真值、裸串 capabilities 子串命中
   （"read" in "readwrite"）、NaN 信任分/门槛过门、容器
   principal secret repr 进审计、裸串 params 照路由、policy
   is_allowed 非真 True 放行；现全判定 fail-closed，审计中性。
3. TeamDelegateRequest approval_required/step_total 强转
   （1/"false"/True）、timeout inf/nan 入模；现 StrictBool/
   StrictInt/FiniteFloat。

验证：守卫先红 3 后绿 3，首批守卫合计 8 passed；回归
network_gateway+team 17 passed（--noconftest 高载标注）。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号派活。存量坏行只清洗不回写不删。
