# WordPress 核查登记（2026-12-26）

新唯一权威 `src/common/wordpress_value.py`（通用形状委托
`crm_value`，rendered/raw 委托 `excerpt_value`）；守卫
`tests/test_wordpress_check_20261226.py`。excerpt-check 已覆盖的
WPPost/WPPage 摘录面未重做，探针先实证后修。

## 真缺陷与修复
1. **kwargs 审批单漏入**：`update_*` 的 `approval_id` 原样进
   WordPress 载荷，垃圾 status 照发，list id 被 quote 成 repr
   路径。现 kwargs 判定（approval_id 剔除、敏感键拒绝、保留键
   不可覆盖、值有限 JSON），id 只认正整数/数字串。
2. **假值强删 + reassign 丢失**：`delete_* force="false"` 真值
   强删；`delete_user(reassign=...)` 根本没发；media/category/
   tag 的 force 参数被忽略。现 force 只认真 bool，reassign
   校验后随 force=true 发送。
3. **列表面崩/逐字拆**：status 裸串 `.value` 崩、categories
   裸串逐字拆、X-WP-Total 垃圾 `int()` 崩整表、坏行崩整表。
   现枚举归一、裸串是一个 id、分页头垃圾读 0、坏行跳过。
4. **读面崩/repr 骑行**：parse media/comment 裸串 title/content
   `.get` 崩，category/tag/user 非 dict 崩；容器 id/username、
   `javascript:` link/avatar/source_url、roles 裸串、extra
   token 骑行。现五类 dataclass 直构与 parse 同判定清洗，
   extra 深拷贝剔敏感键并清非 http(s) URL 串。
5. **connect 假身份**：`id="false"` 照样 CONNECTED。现当前用户
   id 须真值正整数，否则 ERROR 拒绝；site name/url 清洗。
6. **写面形状照发**：create_user roles 裸串、create_comment
   容器 content/post 注入串/status banana/javascript
   author_url、upload 路径文件名/字符串 file_content/post
   注入串。现全判定，垃圾零调用拒绝；Retry-After 有界判定。

## 验证
守卫 6 passed；回归 excerpt+WP dataclass+fake-connected
19 passed（`--noconftest` 高载如实标注，终态以 CI 为准）；
ruff F,E9 净。

## 登记残留
存量坏行读面清洗不回写（删数据待 Hughes 批）；kwargs 扩展字段
内部语义归 WordPress 服务端判定；真 WordPress 账号未验。
