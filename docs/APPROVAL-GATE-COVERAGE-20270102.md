# 审批门禁覆盖矩阵 (2027-01-02)

| 入口 | 机制 | 状态 |
|---|---|---|
| scheduler任务领取 | owner_approval.check in claim, approval_blocked事件 | 已接 |
| 固定动作类型 | ENTRY_ACTIONS枚举11动作,未知动作拒绝 | 已接 |
| 合并/Release/切换等CLI | owner_approval.py guard <action> exit2阻止 | 已接 |
| fail-closed | DB损坏/审计写失败/状态不明/commit或scope不符/条件未满足→阻止 | 已接+负控 |
| TOCTOU | authorize短时token绑item+commit+scope,verify重查状态(撤销即失效) | 已接+负控 |
| GitHub main保护 | 47必需检查,force-push禁,reviews=null,enforce_admins=false | 服务端实查;管理员可绕过=限制 |
| Release/生产部署Environment | production+production-release环境required_reviewers=Hughes(yhd952700-prog),ci-cd production job已绑environment:production | 服务端已配 |
| approval-gate-verify workflow | PR路径触发;dispatch须workflow在默认分支,恢复分支上404 | 限制:合main后才可dispatch,未假装生效 |
| 直接git push main/API合并 | 本地门禁拦不住有权限者直推;靠分支保护必需检查+流程 | 限制如实 |
| 自动提醒 | 未接,巡检读台账 | 缺口 |
| 自批伪造 | transition批准仅owner/controller且basis须引Hughes,agent自批拒绝 | 已修+负控;本地有写权限者仍可冒充controller=限制 |
| token真实调用方 | 库级机制,CLI无authorize子命令,无真实merge脚本调用 | 缺口P2 |
| production-release绑定 | 未绑workflow | 缺口P2 |
