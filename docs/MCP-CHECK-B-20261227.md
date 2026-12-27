# MCP-CHECK-B 20261227 插件核查续批（审批流残留面）

判定扩唯一权威 `src/common/mcp_value.py`（identity/arguments/
claim/result/reason）；mcp-check 20261226 注册/发现/适配器形状、
sweep2 visible/enabled/classify、sweep3 store 跨进程锁/bridge
串行/timeout 取消已判定面未重做。本批查写类审批流
`src/mcp_client/approval_flow.py` 残留面，探针先实证。

真缺陷与修复：
1. **批/驳假值放行**：`decide_write_call(approved="false")`
   真值读批准，approver/reason 容器照进 store。现只有真
   bool 能批/驳，approver/reason 判定，垃圾零 store 调用
   回 `invalid_decision`。
2. **建单容器身份落盘**：server/tool/submitted_by/bot/agent/
   space/vault 单号容器 repr 进审批记录与标题，arguments
   裸串崩、list-of-pairs 照收、NaN 照存。现全判定，垃圾
   中性 ValueError 零建单零回吐；arguments 有界 JSON dict
   精确副本（不截断、不删键，机主批的就是执行的）。
3. **篡改 status 骑行**：容器 server/tool/身份 repr 回网关、
   arguments 非 dict 照回、`executed=bool("false")` 读已
   执行、非 dict approval/run 行崩。现读面全判定清洗，
   claim 只有真记录读已执行。
4. **复用匹配崩**：篡改候选行/inputs/variables 非 dict 崩
   建单事务，容器身份 str() 匹配。现坏行跳过、身份判定
   比较、approval_id 判定后才复用。
5. **执行烧 claim 后才崩**：executor 非 callable、actor
   容器、pause_exceptions 垃圾都在认领后崩/骑行，写单
   at-most-once 认领被烧废。现认领前全判定拒绝不烧
   claim；executor 结果非文本读空不 repr；store outcome
   垃圾读中性 `not_claimed`。

验证：守卫 `tests/test_mcp_check_b_guards.py` 先红 5 后绿 5；
回归 claim-cas/idempotent/approval-binding/s3-4 共 25 过
（`--noconftest` 高载标注），3 红为 tools venv 缺
requests_toolbelt 既有环境（fastmcp 同类，终态 CI）；
ruff F,E9 净。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删）；真外部 MCP server/真账号、
Windows 真机、CI 终态未验。
