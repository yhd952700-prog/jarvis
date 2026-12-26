# ZENDESK-CHECK 2026-12-26

范围：Zendesk 适配器本体（工单/评论/附件/用户/组织/
搜索/字段/表单/满意度/配置/请求面）。crm/hubspot/
salesforce/bulk/jira 既有权威不重做，通用形状委托
crm_value，生产面归 enterprise_value。探针先实证：

1. **配置垃圾崩/骑行**：base_url 为 list 时 AttributeError
   崩构造、javascript: 原样骑行、name list/timeout NaN
   原样进请求。现 zendesk_base_url 只认 http(s) 有 host
   无 userinfo（Zendesk 无官方默认实例，垃圾拒绝），
   name/凭据/超时垃圾归一，auth_type 垃圾回 Basic。
2. **kwargs 覆盖内部字段 + 审批单漏入**：create_ticket
   kwargs 可静默改写 comment/requester，中央审批门的
   approval_id 经 **kwargs 原样进工单载荷。现 kwargs
   键标识、值有限 JSON、具名/内部字段拒绝覆盖，
   approval_id 不进载荷；create/update 其余字段
   （主题/优先级/状态/类型/标签/自定义字段/指派/邮箱）
   先全判后调用，垃圾零调用拒绝；tags/uploads 裸字符串
   是一个条目；custom_fields 只认 [{id, value}]。
3. **评论私密假值变公开**：comment_public/public="false"
   字符串照发（真值读公开）。现只认真 bool；用户
   verified、组织 shared_*、字段 required/active、
   active_only 同口径。
4. **列表/搜索形状**：status 传字符串 AttributeError
   崩、page_size 字符串/负数照发、坏行崩整表、count
   字符串骑行、search query list/search_type 垃圾照发、
   满意度 score/时间垃圾照发。现枚举词表（Enum/文字
   归一）、分页带宽、坏行跳过、count 清洗、分页链接
   只认 http(s)。
5. **附件上传注入**：filename 未转义拼 URL，
   a&token= 可注入查询参数；file_content 字符串迟崩。
   现文件名单名判定 + urlencode、内容须有界 bytes、
   content_type/token 判定；上传响应 attachment 嵌套
   与 token 正确解析。
6. **读面解析崩/冒充**：id/subject/name list 原样骑行，
   user active/verified="false" 读真，comment
   public="false" 读公开，tags 裸串骑行，url
   javascript: 骑行，extra 与原载荷别名。现全部清洗
   读空，旗标在场只认真 True，extra 深拷贝。
7. **请求面**：空 dict json_body 不发体、Retry-After
   垃圾 float 崩。现空体照发 {}，Retry-After 有界清洗。

新唯一权威 `src/common/zendesk_value.py`。
验证：守卫见 `tests/test_zendesk_check_20261226.py`；
终态以 CI 为准。

残留：存量坏行不回写；Zendesk 真账号未验。
