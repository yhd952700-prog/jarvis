# GOVERNANCE-CHECK 2026-12-26 治理核查

范围：治理面本体判定——防注入围栏/提示组装、TS 治理判定裁定形状、
claim/白名单/在途登记身份、存量状态时间戳、威胁扫描/安全链/急停
开关。owner-check-b 已覆盖 owner 旗标/急停解除/scope 落空/存量容器
清洗，不重做。判定新唯一权威 `src/common/governance_value.py`
（owner 旗标仍归 `owner_value`）。

## 真缺陷与修复（探针先实证）
1. 外部资料围栏可伪造：source 含结束标记/换行原样进围栏头，外部
   内容可伪造「外部资料结束」；source list 变 repr。现 source 单行
   清洗去围栏括号，非字符串正文读空不 repr。
2. `sanitize_prompt_parts("abc")` 裸字符串逐字拆成 a/b/c 三段；
   现裸串是一段，dict/None 读空，段数封顶 1000。
3. TS 裁定形状不判定：category list 原样返回、`high_risk="false"`
   bool() 读 True、level 123 照收，level/tool list str() 化 repr
   进 IPC。现入参先判定，裁定 category 单行文字、high_risk 真
   bool、level 在分级词表内，否则 fail-closed 拒绝。
4. claim/白名单/在途身份 repr 化：`claim(['a'],'')` 成功 holder 空，
   `grant_tool(['bot'],'')` 静默物化显式空白名单锁死该 Bot，
   在途重复 op_id 覆盖丢失取消句柄、`cancellable="false"` 读可
   取消。现身份全判定，空/垃圾拒绝零变更，重复 op 另发 id，
   cancellable 只认真 True，登记封顶 10000。
5. 存量垃圾骑行状态面：paused_at inf、triggered_at 文本、
   stop_kind list、claims bot_key list/at nan 原样进 status/
   list_claims JSON。现时间戳有限判定、stop_kind 固定
   human_sovereign、pending/暂停/claim 内层清洗，坏行跳过不回写。
6. 威胁扫描：非 dict 请求 AttributeError 崩、循环 dict
   RecursionError、`requested_scope="l7"` 小写漏判越权、委托证据
   repr 无界。现非 dict 读 POLICY_BYPASS 阻断，文本提取迭代
   防环封顶，scope 大小写/空格容忍判定，证据有界。
7. 安全链：垃圾 scope/permission/principal 进内核、内核裁定非
   dict 崩、审计列表无界增长。现入参判定、垃圾 scope/permission
   或裁定形状直接 deny、审计封顶 1000。
8. EmergencyControl reason list 原样存取；现单行清洗封顶 500。

## 验证
守卫 `tests/test_governance_check_20261226.py` 先红（权威缺失）
后绿 6 passed；回归 governance-control/governance/owner-check-b/
estop 共 53 passed + 1 稀疏树缺前端文件环境红（--noconftest
主机高载，终态以 CI 为准）；guard 分类补 BULK/DELIVERABLE/
EVIDENCE/OWNER-CHECK-B 漂移。

残留：存量坏行读面清洗不回写（删数据待 Hughes 批）；常驻旧树
未含修复；CI 终态未验。
