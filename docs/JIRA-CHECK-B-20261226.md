# JIRA-CHECK-B 2026-12-26

范围：jira-check 残留面（connect 身份/读面 URL/extra/
数据类直构/冲刺名/转场字段），既有判定不重做。探针先实证：

1. **假身份连接**：myself 返回空 dict 仍 CONNECTED。现
   jira_identity_ok 须合法 accountId，否则 ERROR 拒绝。
2. **读面 URL 骑行**：看板 self/附件 content/thumbnail/
   项目与用户头像 javascript:/data: 原样进链接。现
   jira_url_value 只认 http(s) 有 host 无 userinfo。
3. **extra 泄密**：approval_id/token 经 extra 原样落记录。
   现 jira_extra_value 深拷贝并剔敏感键（委托 excerpt
   clean_extra 既有权威）。
4. **数据类直构照信**：JiraIssue key list/summary dict/
   story_points="false"、JiraUser active="false"、
   JiraSprint id="false" 照存。现各数据类 __post_init__
   同判定清洗，旗标只认真 True。
5. **冲刺名恒空/转场偷换**：customfield_10020 未解析
   sprint 恒空，现 jira_sprint_name 清洗解析；转场 fields
   可带 project 偷换归属，现 project/issuetype/key/id/self
   拒绝且零调用。

新判定并入唯一权威 `src/common/jira_value.py`。
验证：守卫见 `tests/test_jira_check_b_20261226.py`；
终态以 CI 为准。

残留：存量坏行不回写；附件上传仍未实现；Jira 真账号未验。
