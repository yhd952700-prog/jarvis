# ENTERPRISE-CHECK-B 2026-12-26

范围：企业邮箱面残留（mail_imap 核心 + enterprise_mail 网关
共用判定；enterprise_apps/salesforce 既有权威不重做，mail-check
此前被执行风险检查阻断未做）。判定扩入既有唯一权威
`src/common/enterprise_value.py`（ent_mail_*）。探针先实证：

1. **配置形状垃圾照收**：username 容器 repr、U+202E/U+200B
   格式字符进登录与 From 信头；use_ssl="false"/1 真值读开
   SSL；主机下划线/首连字符/空标签照进 DNS 与 SSRF 守卫。
   现 ent_mail_host/username/flag 判定，尾点 FQDN 归一。
2. **密码形状崩面**：容器/空/巨长密码照进 login，
   TypeError 不分档崩。现连接前 ent_mail_password 拒绝，
   不 strip（空格可合法）。
3. **邮件编号拼命令面**：带空格/阿拉伯数字/巨长 UID 照拼
   进 IMAP UID 命令。现 ASCII 数字 1..10 位正整数归一。
4. **发信字段容器 repr**：subject/body 容器 str() 化冒充
   正文发出；主题校验上限 998 却发送静默截断 300 假成功。
   现容器拒绝、主题全量发送不截断；approval_id 纯空白
   归一 None（审批门 fail-closed）。
5. **limit 负数静默**：limit=-5/0 静默读 1/20。现真整数
   >=1 拒绝垃圾、上限钳 50。
6. **出参无界**：信头值/附件名无界、附件数无界、服务器
   返回非数字 id 照拼 FETCH、封数垃圾/负数。现信头清洗
   封顶 1000、附件名 255/数 100、id 只认数字、封数判定。

验证：守卫 `tests/test_enterprise_check_b_20261226.py`
先红 6 后绿；回归 enterprise_mail+enterprise-check 23 passed
（--noconftest 高载，终态以 CI 为准）。

残留：存量坏行不回写（删数据待 Hughes 批）；真邮箱账号未验；
网关模型上限与核心口径 schema 化归 openapi 再生批。
