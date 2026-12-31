# IMPORT-CHECK 20261226

范围：知识/记忆回导残留面（`data_portability.import_knowledge`
/ `import_memories`）。export-check 已覆盖便携导出组装/落盘、
ingest-check 已覆盖知识入库入口、memory 写上限已在案，未重做；
本批查回导形状判定，探针先实证。

判定唯一权威 `src/common/import_value.py`，旗标委托
upgrade_value、单行文本委托 capability_value、标签列表委托
memory_value。

真缺陷（探针先实证）：
1. documents/entries 裸串逐字拆成 submitted 计数假 ok，
   dict 照迭代键、int 崩 TypeError。现行表只认 list，
   垃圾 400 拒绝。
2. 容器 text/title/source/document_id repr 进 ingest
   （`['secret']` 当正文导入）；容器记忆 text/source/space_id
   repr 落库。现正文只认文本（容器行跳过），标签单行判定
   读默认，超长文本截断口径不变。
3. 知识回导无界：任意多篇、单篇任意大正文直进 ingest。
   现上限 10000 篇（请求模型同闸）、单篇 200000 字跳过，
   与记忆回导/知识内容判定同量级。
4. service status `enabled="false"` 真值读照导入、非 dict
   status 崩 AttributeError。现只认 dict 且 enabled 只有
   真 True，reason 单行判定。
5. ingest outcome 非 dict 崩 `.get` 拖垮整批；
   `deduplicated="false"` 真值读假报已去重。现非 dict
   该篇失败计数、只有真 True 算去重。
6. 记忆 tags 容器/数字/bool repr 成标签落库；banana
   created_at 照存成去重键。现标签只认文本条目，
   created_at 只认 ISO 时间戳、垃圾用当前时间。

验证：守卫先红 5 后绿 5；回归 data_portability +
memory_import_space 合计 14 passed（--noconftest 高载
如实标注，终态以 CI 为准）。
存量坏行不回写（删数据待 Hughes 批）。
