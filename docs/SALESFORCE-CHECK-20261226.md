# SALESFORCE-CHECK 2026-12-26

范围：Salesforce 非 Bulk 面——对象 CRUD 写面、便利面、SOQL
查询/分页、Chatter、用户、元数据与各读面解析。bulk-check
已覆盖的 Bulk Job 写/读/bulk_insert 不重做；SOQL 字面量转义
归 query_text 既有权威。

新唯一权威 `src/common/salesforce_value.py`，探针先实证：

1. **假成功**：`create_record` 响应 `success="false"` 真值读成
   成功并回 list id；upsert `created="false"` 读成已创建。现
   success/created 只认真 True，id 须合法 token，errors 有界
   清洗。写面 object/字段键/字段值先判定（字段 dict 非空有界、
   键为字段标识、值须有限 JSON，NaN 不再照发），零调用拒绝；
   update/delete 坏 id 不再 str() 化进 URL。
2. **便利面无判定**：kwargs 可覆盖 Name/Subject 等具名参数，
   amount NaN、close_date 垃圾、list name/subject 照发。现具名
   字段重复拒绝，name/subject 有界文字、amount 有限、close_date
   真日期、关联 id token。
3. **SOQL 面**：`include_all="false"` 真值切 queryAll（连已删
   记录一起查）；`query_users` 字段裸字符串逐字拆（`N,a,m,e`）、
   字段项可注入 SOQL 片段；`query_more` 接受 `../../` 穿越与
   外链地址带 Bearer 请求；max_pages 字符串崩。现 include_all
   真 bool、字段列表逐项字段标识（裸串是一个字段）、分页地址
   只认规范 `/services/data/vX.Y/query/...`、max_pages 有界真
   整数、SOQL 有界、search_term 形状判定后走既有转义。
   query_filter 仍是调用方负责语义的 WHERE 片段，只判形状。
4. **读面崩/骑行**：query 结果 records 非 list、attributes 非
   dict 崩；totalSize/done 垃圾原样（done=`"false"`）；count
   expr0 字符串原样回；feed elements/element/body/parent 垃圾
   崩、extra 别名；user is_active=`"false"` 读成活跃、username
   list 骑行；describe/picklist 非 list 原样回、行非 dict 崩。
   现全部读面清洗：坏行跳过、计数只认真整数、done/next 地址
   判定、extra/attributes 副本。
5. **Chatter 写面**：parent list、text list、feed_type 垃圾照
   发（feed_type 此前根本未用）。现 parent token、text 有界
   非空、feed_type/page_size/sort 词表与带宽判定。
6. **配置/请求面**：api_version list str() 化进 URL、整数 59
   出 `v59`、extra 非 dict 崩构造；空 dict json_body 不发体；
   Retry-After 垃圾 float 崩；错误载荷 list 首项非 dict 崩。
   现版本只认 `59.0` 形或整数主版本归一、extra 坏形状回默认、
   空体照发 `{}`、Retry-After 有界清洗、错误 message 有界。

验证：守卫先红（权威缺失）后绿，见
`tests/test_salesforce_check_20261226.py`；终态以 CI 为准。

残留：存量坏行不回写；Salesforce 真账号未验；query_filter
语义仍由调用方负责；get_bulk_job_results 返回形归 Bulk 面。
