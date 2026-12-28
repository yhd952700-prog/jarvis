# REDTEAM-CHECK-M 20261228

Hughes批六块天花板+24家对手+红队续批：审批残留/预算残留/前科复打。
探针只临时目录先实证全中；redteam 首批-l 已判定面未重做。

## 打穿的洞与修复（唯一权威）
1. Windows 别名/路径身份照骑审批+预算全脸：CON/con.txt/nul/COM1、
   尾点 alice.、ADS alice:ads、斜杠 a/b、穿越 ../alice 照作
   approval space_id/approval_id/identity/binding session-space-bot/
   rule_id/exact_token 与 budget task/agent/space/reservation/
   release id/seq tag，与裸身份并存——第二审批身份、第二预算桶；
   空间/成员/OAuth/账本面早已拒绝（space-check-c/redteam-f/oauth-f）。
   现委托 path_value.component_or_none 同判；café/中文/ai_gate/
   workflow.approved 保留。rule created_by/source_approval_id
   别名形读空。
2. 分隔符命名空间前缀第二身份：human/alice、human∕alice、
   human⁄alice、human|alice 照骑。approval _reserved_identity
   分隔符拼写归一同判；budget 重复前缀清单删除，委托 approval
   唯一权威。

## 验证
守卫 tests/test_redteam_check_m_20261228.py 先红 3 后绿 5 passed。
窄回归 redteam 首批-l+m + approval-i + budget-i 59 passed/2 红
（--noconftest 高载标注；2 红 stash 实证基线同红，非本批：
approval-i shadow、budget-i 2999 release 行）。ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。
前科复打：null/human:/agent:/space: 保留身份仍闭。

## 残留/未验
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：Windows 别名/路径身份今后审批/预算面拒绝，存量此类
行读面判无效/跳过。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
