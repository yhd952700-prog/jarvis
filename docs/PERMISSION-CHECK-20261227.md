# PERMISSION-CHECK 续批 2026-12-27 权限核查

范围：runtime 工具执行闸残留形状面——`map_tool` 工具名/
自报 operation、`check_tool` peek/claim 旗标与 agent/tool
身份、evaluation 结果形状、claim wrappers、待批查找坏行。
权限中心本体（20261226）、expires_at（centre-next）、
identity/principal/policy/owner/approval 已判定面不重做。
探针先实证。

## 真缺陷与修复（扩唯一权威 src/common/permission_value.py）

新判定：`tool_name_or_none`、`declared_operation_texts`、
`evaluation_or_none`，接 `runtime_gate` 全面。

1. **容器/无界工具名 repr 骑行**：`map_tool(["payment",
   secret])` 经 `str()` 把 repr 变 operation（secret 上决策/
   审批卡），10 万字工具名成 10 万字 operation。现工具名
   只认有界单 token，垃圾按未知工具 `call_tool`，check 层
   标识无效直接 deny。
2. **自报 operation 藏容器降级**：`operation_type=
   ["payment"]`/`{"op":"payment"}`/裸串 args 曾被忽略，
   read_file 自报保留操作仍按 read 放行。现容器内有界文本
   全扫描只许升级，垃圾自报形状升级过只读。
3. **peek/claim 假值旗标**：`peek="false"` 真值进预检路
   （不建单不消费）、`claim="false"` 进认领路。现只认真
   True。容器 agent_id 曾 repr 进 actor 照常 evaluate，
   现判定无效 deny；tool_id/session_id 同判定。
4. **evaluation 假值放行/非 dict 崩闸**：`allowed="false"`
   真值放行已配置员工、`agent_exists="false"` 跳过未知
   员工分支、非 dict evaluation 崩 check_tool。现
   evaluation_or_none 只认 canonical True 旗标、理由有界
   判定文本，垃圾 deny。评估异常原文（含 secret）曾回吐
   reason，现只留异常类型名。
5. **claim wrappers 逐字拆**：`release_claims("claim123")`
   经 `list()` 拆成单字逐个 release（finalize/complete
   同），绕过 service 层 claim_ids_or_empty。现三 wrapper
   + detailed 全走唯一权威（裸串一个 claim、容器条目
   丢弃），agent/reason 判定，finalize 只认真 True 成功。
6. **待批查找坏行崩/到期判定崩**：list 返回垃圾行
   `req.get` 崩；iso_expired 判定故障（sidecar 不可用）
   崩闸。现坏行跳过、到期判定故障按已过期 fail-closed。
   advanced_config 非 dict 形状曾崩进 except 绕过 MCP/
   Skill 关闭检查，现形状判定后照常查关闭开关。

## 验证

守卫 `tests/test_permission_check_20261227.py` 先红 5 后绿
5 passed。回归 permission 20261226+center+expires：
14 passed，4 failed + 29 errors 为 sparse 树缺 sidecar
（`sidecar/src/server.ts` 不在 sparse 集）既有环境，
stash 前后同红核验（4 failed/1 passed 两边一致），
`--noconftest` 高载标注，终态以 CI 为准。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。

如实未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真 sidecar 到期判定、真模型/真渠道。
