# SPREADSHEET-CHECK 20261227

范围：表格读面残留（`read_xlsx_rows` 工具读面 +
`_extract_xlsx` 表数/单元格 + `data_openpyxl_read`
包装）；document a/b/c 生成面、csv 已判定面未重做，
探针只临时目录实证。

真缺陷与修复（判定唯一权威
`src/common/spreadsheet_value.py`）：
1. 无界回吐：5003 列、32767 字单元格、任意多工作表
   名全回调用方。现列封顶 100、单元格文本 5000、
   表名 100，截断如实标 `truncated`。
2. 垃圾参数：max_rows `"false"`/None 裸崩、负数假空、
   True 读 1。现 exact int 1..1000 中性拒绝；容器
   sheet 的 KeyError repr 骑行 secret，现判定后中性
   「没有这个 sheet」；容器/垃圾 path 绝不 str()。
3. 无 zip 炸弹守卫：200MB 声明解压成员照读（提取面
   `_zip_is_safe` 有守卫，工具读面没有）。现同口径
   150MB 声明体积解析前拒绝。
4. evil str 子类被工具包装照收（path 成功读、sheet
   钩子崩）。现 exact 类型判定。
5. 提取面：工作表数无界（空表标题行无界进正文）、
   单单元格文本无界 join 后才查字符上限。现表数
   封顶 100 并注记、单元格文本封顶 5000。

验证：守卫先红 4 后绿 4 passed；窄回归守卫+
tools-ax+document a/b/c 27 passed / 2 红为本机
venv 缺 reportlab/pptx 既有环境，stash 对照同红
（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
