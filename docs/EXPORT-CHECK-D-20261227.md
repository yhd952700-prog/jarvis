# EXPORT-CHECK-D 20261227

范围：导出残留面（ops 台账下钻 CSV 导出 + 审计报告
JSON/CSV 导出）。portable/org/distill/employee/
audit-jsonl/finance/health 导出已判定，未重做；
本批探针先实证。

判定委托既有唯一权威：CSV 公式防护 `csv_guard`
（csv_safe_cell）、敏感键清洗 `export_value`
（clean_export_value），不另立副本。

真缺陷（探针先实证）：
1. ops CSV：model `=2+5`、key `@SUM(1)`、session `+x`、
   correlation `-x`、route `\t=x` 原样进 CSV，电子表格
   打开即执行公式。现全字段 csv_safe_cell 中和。
2. 审计 CSV：principal `=alice`、permission `@x`、
   scope `+L1`、result `-allow`、reason `=cmd` 原样
   进 CSV。现全单元格 csv_safe_cell 中和。
3. 审计 JSON：metadata `api_key` 原样随包导出。
   现 clean_export_value 剥离敏感键，非敏感保留。

验证：守卫先红 3 后绿 3；回归守卫+审计导出+csv-guard
14 passed，旧导出三批+ops 下钻 23 passed
（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。
存量坏行不回写不删（删数据 Hughes 已批，须备份+清单+
CI 绿轮）。
