# Confluence 核查登记 2026-12-26

唯一权威 `src/common/confluence_value.py`（通用判定委托
`crm_value`，路径转义归 `path_quote`，摘录清洗归
`excerpt_value`，不重判）。守卫
`tests/test_confluence_check_20261226.py`。

## 真缺陷与修复（探针先实证）

1. kwargs 覆盖/审批单漏入：`create_page` 的 space/type/
   ancestors、`update_page` 的 version 可被 kwargs 静默改写，
   `approval_id` 进载荷。现保留键拒绝、零调用，审批单丢弃。
2. 形状垃圾照发/崩面：list title/space_key 照发，status
   字符串 AttributeError 崩，limit/start 垃圾照发，
   get_page list id unhashable 崩。现写面全判定，枚举
   Enum/文字归一，未知拒绝。
3. CQL 注入：`search_by_title` 标题/空间引号可逃逸改写
   搜索范围。现字面量转义、type 枚举判定。
4. 读面崩整表/repr 骑行：坏 type/status、space/ancestors/
   body/homepage/metadata/history 字符串形状、坏行
   （pages/labels/comments/users/groups/templates/spaces/
   attachments）全崩；id/title 容器骑行、history_latest
   "false" 读真、webui javascript: 骑行、extra 别名。
   现坏行跳过、字段清洗、旗标只认真 True、链接只认
   http(s)/站内相对、extra 深拷贝，数据类直构同判定。
5. connect 假身份：无/垃圾 accountId 照样 CONNECTED。
   现须真 accountId，否则 ERROR 拒绝。
6. 标签裸串逐字拆（"urgent" 变 6 个单字标签）；附件
   filename 路径、file_data 非 bytes、content_type 垃圾、
   comment 换行进请求头。现全判定。
7. `_api_call` 非 dict 应答崩调用方 .get；429 Retry-After
   写死 60。现非对象应答报错、Retry-After 有界判定。

## 残留/未验

存量坏行读面清洗不回写（删数据待 Hughes 批）；body
storage 内部 XHTML 不逐判；CI 终态、全量 conftest、
常驻旧树、Confluence 真账号未验。
