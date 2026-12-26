# JIRA-CHECK 2026-12-26

范围：Jira 适配器本体（议题/搜索/项目/用户/看板/冲刺/
评论/附件/配置/请求面）。crm/hubspot/salesforce/bulk
既有权威不重做，通用形状委托 crm_value，生产面归
enterprise_value。探针先实证：

1. **配置垃圾崩/骑行**：base_url 为 list 时 AttributeError
   崩构造、javascript: 原样骑行、name list/timeout NaN
   原样进请求。现 jira_base_url 只认 http(s) 有 host 无
   userinfo（Jira 无官方默认实例，垃圾拒绝），name/凭据/
   超时垃圾归一，auth_type 垃圾回 Basic。
2. **custom_fields 覆盖具名字段**：custom_fields 可静默
   改写 summary/project。现只认 customfield_<数字> 且
   值须有限 JSON；create/update 其余字段（项目键/摘要/
   类型/优先级/指派人/标签/组件/到期日/故事点/epic）
   先全判后调用，垃圾零调用拒绝；labels/components
   裸字符串是一个条目（此前 components 逐字拆）；创建
   响应 key 垃圾不再骑行进 get_issue。
3. **评论私密假值变公开**：is_public="false" 真值读成
   公开。现只认真 bool；assign 坏 account_id 拒绝
   （None 取消指派保留）；冲刺 id/日期/名称判定。
4. **搜索/列表形状**：jql list、startAt 字符串、
   maxResults 负数照发；fields 裸字符串逐字/崩。现
   jql/分页/fields 判定，裸串是一个字段；项目/用户/
   看板/冲刺/评论列表坏行跳过、total 清洗、状态/版本
   只回深拷贝 dict 行（此前原样透传垃圾）。
5. **transition 坏行崩**：transitions 含字符串行
   AttributeError，id 为 list 也能命中。现坏行跳过，
   id 只认文字/整数 token。
6. **读面解析崩/冒充**：fields/issuetype/assignee 垃圾
   形状崩整议题；任一数值 customfield 被启发式冒充
   故事点；user active="false" 读活跃；sprint id
   字符串骑行；extra 与原载荷别名。现全部清洗读空，
   故事点只认 customfield_10016 真有限数，active
   在场只认真 True，extra 深拷贝，ADF 嵌套垃圾跳过。
7. **请求面**：空 dict json_body 不发体、Retry-After
   垃圾 float 崩。现空体照发 {}，Retry-After 有界清洗。

新唯一权威 `src/common/jira_value.py`。
验证：守卫见 `tests/test_jira_check_20261226.py`；
终态以 CI 为准。

残留：存量坏行不回写；附件上传仍未实现（诚实
NotImplemented，先判形状）；Jira 真账号未验；
Zendesk 本体另批。
