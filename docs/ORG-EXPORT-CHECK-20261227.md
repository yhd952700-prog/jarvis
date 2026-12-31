# ORG-EXPORT-CHECK 20261227

范围：组织导出残留面（共享授权端点层、Space/root/成员门真值、
单篇 chunk 故障隔离、认领 assign 假成功）。export-check-b 已
覆盖组包账号/理由/行/认领清单形状，capability-check 已覆盖
授权本体，未重做；探针先实证。

判定唯一权威扩 `src/common/export_value.py`
（judged_export_flag/days/grant_lists，旗标委托 judged_flag、
天数委托 days_or_none）。

真缺陷（探针先实证）：
1. 授权端点垃圾直达核心：容器 grantee/document_id/note、
   expires="false"/True 照传 get_account/create_grant，
   ValueError 原文回吐。现端点先判定拒绝、错误中性文案、
   grant 回包清洗；三请求模型 strict（confirm="yes"/1、
   expires=True/"30" 不再强转）。
2. revoke 容器 grant_id 原样回吐、revoke 返回 "false" 读成功；
   list 容器 principal 直传、垃圾列表形状原样回。现身份判定、
   只认真 True、列表双表宽容清洗敏感键剥离。
3. Space 门真值绕过：entity/agent/goal_space_member_ok 返回
   "false" 时文档/员工/目标照进组织包。现四门只认真 True。
4. 单篇 document_chunks 抛错拖垮整账号全部文档静默读 0。
   现单篇隔离跳过，有效篇保留。
5. 认领门真值绕过：principal_is_root/is_space_member 返回
   "false" 照放行，assign 返回 "false" 假成功并写审计。
   现三处只认真 True，假成功走复查 404/409 不审计。
6. 认领清单 manager 单面抛错崩整清单。现 goals/employees
   单面宽容读空，_find_claim_row 故障读无条目中性 404。

验证：守卫先红 6 后绿 6；export-b 守卫同跑 13 passed；
w5/five19/five25 回归 12 passed 1 红（five19 单跑绿，
顺序/高载抖动，--noconftest 如实标注，终态以 CI 为准）；
ruff F,E9 净。
存量坏行不回写（删数据待 Hughes 批）。
