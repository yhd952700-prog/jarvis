# XLSX-CHECK 20261227

范围：台账 xlsx 解析器残留面（`src/tasks/content_patrol.py`
ExcelLedgerSource zip/XML 只读解析）；spreadsheet 工具读面、
document a/b/c/d 生成面、content 数据面已判定面未重做，
探针只临时目录实证。判定扩唯一权威
`src/common/spreadsheet_value.py`。

真缺陷与修复：
1. 无 zip 炸弹守卫：声明解压 400MB 照读。现解析前
   `check_xlsx_zip_declared_size` 同口径 150MB 拒绝。
2. inf/NaN 数字格裸崩 OverflowError/ValueError。现
   `judged_ledger_number` 只认有限数，垃圾读 None。
3. 布尔格读计划数 1、错误格 #DIV/0! 刮成完成数 0。
   现 t=b/e 格读 None，绝不冒充计数。
4. 重复 worksheet zip 条目后者胜静默换表。现相关条目
   重复 fail-closed 拒绝。
5. 表数/行数/共享字符串无界（300 表 notes 无界、2 万行
   全解析）。现表 100、总行 100000、共享字符串 1000000
   封顶超限 fail-closed，逐表解析不全量预读，单元格
   文本封顶 5000。
6. veryHidden 表照计台账行、孤儿 worksheet 照计、表序
   按文件名。现 workbook.xml 在场时按 sheets+rels 映射
   workbook 顺序，只计可见表，映射垃圾 fail-closed；
   无 workbook 最小夹具回退 sorted。

验证：守卫先红 6 后绿 6 passed；窄回归守卫+spreadsheet+
content+content_patrol 39 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真台账文件。
