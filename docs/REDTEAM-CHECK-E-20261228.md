# REDTEAM-CHECK-E 20261228

Hughes批六块天花板+24家对手+红队续批：预算残留/审批残留/前科复打。
探针只临时目录，先实证全中。

## 打穿的洞与修复（唯一权威，不另立副本）
1. 预算保留占位照骑：`null`/`none`/`undefined`/`n/a`（含全角/大小写）
   照作 task/agent/reservation 身份，其他权威全拒、预算漏。现
   `budget_value._reserved_identity` 同口径拒绝；`null corp`/`café 团队` 保留。
2. 审批 `human:` 第二身份：`human:alice` 照骑 identity/space/approval_id/
   binding/rule/exact_token，与真 `alice` 并存（预算早拒 human:）。
   现 `approval_value._reserved_identity` 补 `human:` 前缀。
3. 包围标记/VS 影子：U+20D0–U+20F0 与变体选择符照骑预算 id/text/
   verdict 键与审批 identity/subject/target/token/status 面
   （redteam-d 只修了 member/space）。现两权威同判拒绝；
   预算 reason 正文 emoji VS、审批 subject ZWNJ 合法面保留。
4. joiner 身份分裂 + 纯标点 target：`alice+ZWJ` 照作审批身份、
   `!!!` 照作 target。现 identity/token 面拒 joiner（正文不受影响），
   target 须有实质，rule target 同滤。

## 前科复打
redteam 首批–d、budget-h、approval-i/g 守卫抽临时目录同跑全绿；
影子 approver、同形预算桶、verdict 影子冲突、保留 decision 键、
同形 status、垃圾 risk 读 HIGH 仍闭合。

## 验证
守卫 `tests/test_redteam_check_e_20261228.py` 先红 4 后绿 5；
窄回归 40 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。存量坏行不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮）。部署注意：保留占位/`human:`/包围标记
身份今后拒绝，存量此类行读面失效。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号审批/结算。
