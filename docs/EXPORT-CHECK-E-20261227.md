# EXPORT-CHECK-E 20261227

范围：导出残留面（GDPR 访问/可携导出 + Article 30
报告导出）。export a–d/portable/org/distill/employee/
audit/finance/health 已判定，未重做；探针先实证。

判定委托既有唯一权威：敏感键清洗 `export_value`
（clean_export_value）、合规形状 `compliance_value`，
不另立副本。

真缺陷（探针先实证）：
1. register_user_data 浅更新活别名：调用方事后改
   原 dict 存量跟着变；导出返回存量活对象，外部改
   导出结果毒化存量。现入库存清洗深拷贝、导出读
   清洗深拷贝。
2. api_key 原样随访问/可携包导出，NaN/object 原样
   进包（非法 JSON/不可序列化）。现敏感键剥离、
   非有限/非标量读 None，类别表同步不列敏感键。
3. 篡改 _user_data 非 dict 时导出 AttributeError 崩。
   现读空。
4. Article 30 报告 records 用 `__dict__` 活别名：
   篡改容器 controller/description（含 secret）原样
   进报告、枚举对象不可 JSON、外部改报告毒化存量；
   篡改 _records 崩。现逐字段判定清洗、枚举读值、
   深拷贝、垃圾表读空。

验证：守卫先红 5 后绿 5；回归导出 a–e+compliance
36 passed（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。
存量坏行不回写不删（删数据 Hughes 已批，须备份+清单+
CI 绿轮）。
