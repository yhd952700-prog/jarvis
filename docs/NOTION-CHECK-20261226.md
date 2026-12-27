# NOTION-CHECK 2026-12-26

Notion 适配器本体核查。判定唯一权威
`src/common/notion_value.py`（通用布尔/计数/深拷贝委托
`crm_value`，配置形状归 `integration_value` 既有权威未
重做）。守卫 `tests/test_notion_check_20261226.py`，
离线 mock，探针先实证、先红后修。

## 真缺陷与修复

1. **形状垃圾照发/崩面**：list id repr 拼路径照发、
   filter/sorts 字符串照发、page_size="x"/True/0/-1
   崩或照发、cursor 123 照发、properties list/空、
   children 字符串/空、icon/cover 字符串照发。现写面
   全判定零调用拒绝，空 update（database/page/block）
   拒绝。
2. **假值旗标/枚举冒充**：archived="false" 照发；
   object_type="page" AttributeError 崩、sort_direction/
   sort_timestamp="banana"、block_type 任意串拼载荷键、
   color="banana"、language 带空白照发。现写面须真
   bool/枚举本体/白名单，读面 archived/has_more/
   has_children 只有真 True。
3. **裸串逐字拆**：append_bulleted_list("abc") 逐字
   拆成三条。现裸串是一个条目，空/容器条目拒绝；
   heading level="x"/True 崩面现判定，真 int 才
   clamp 1..3。
4. **RichText/Filter 直构骑行**：容器 text、bold=
   "false"、javascript:/userinfo href、容器 property、
   不可序列化 filter value 原样进载荷。现直构同判定。
5. **读面崩整表/repr 骑行**：results 坏行崩整表，
   id/title/url 容器骑行、javascript: url/avatar、
   parent/person/bot 字符串崩、plain_text 容器 join
   崩、cursor 123、extra 浅别名。现坏行/无 id 行
   跳过、字段清洗、extra 深拷贝，数据类直构同判定。
6. **connect 身份**：bot 字符串崩、无 id 照样
   CONNECTED 骑行。现无合法 bot id 读 ERROR 拒绝，
   workspace 名/id 清洗。
7. **只读调用面**（notion_connect）：_entity_out
   str() repr 骑行、archived="false" 读真、page_size
   min() 崩、list query 照发。现同走 notion_value，
   垃圾搜索读 error 零调用、垃圾 page_id 拒绝。

## 残留

- 存量坏行不回写（删数据待 Hughes 批）。
- properties/filter/children 内部形状只判 JSON 有界
  dict/list，不逐属性判 Notion schema（服务端权威）。
- CI 终态、全量 conftest、常驻旧树、Notion 真
  账号未验，终局证明仍是 CI。
