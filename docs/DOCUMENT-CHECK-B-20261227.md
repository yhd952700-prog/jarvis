# DOCUMENT-CHECK-B 20261227

范围：文档残留面续批。document-check 20261226 生成形状、
pdf-check limits 适配已判定面未重做，探针只临时目录实证。

真缺陷与修复（判定扩唯一权威 `src/common/document_value.py`）：
1. evil str/dict/list/int 子类钩子崩且 secret 原文外抛
   （标题 strip、序列 iter、sheet/slide get、网关文件名/
   space len）。现全 exact 类型判定，钩子不跑；evil
   sheet/slide 读非对象判坏，evil 序列判坏。
2. 敏感键变体骑行：`accessToken`/`Api-Key`/`APIKEY`/
   `refreshToken` 原样进文档行。现归一化（小写去 _/-）
   剥离，嵌套同判，普通键保活。
3. 巨数单元格崩 500：`10**400` 单元格 openpyxl
   OverflowError、巨 int 标题/文本 int->str 上限崩。现
   单元格 int 封顶 10^15、文本 int 封顶 10^18，判
   ValueError 网关回 400。
4. 读面无界：行/块 50 万字文本原样骑行、文档 id
   50 万字/换行照收。现清洗文本封顶 10 万字、键数/
   键长封顶、id 有界单 token。
5. 网关请求无界字符串：段落/表格单元格 50 万字、
   表格 1 万列照收进生成。现段落/单元格上限 5000 字、
   表格上限 32 列（与 TS 限额核心一致）。

验证：守卫先红 5 后绿 5；窄回归守卫+旧守卫+dual
limits+generate 16 passed / 6 红为本机缺 reportlab/pptx
既有环境，stash 对照同 6 红（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 reportlab/pptx 渲染、真账号。
