# DOCUMENT-CHECK-C 20261227

范围：文档残留面续批 c。document a/b、pdf limits 已判定
面未重做，探针只临时目录实证。

真缺陷与修复（判定扩唯一权威 `src/common/document_value.py`）：
1. 篡改 verdict 照回填：空表名 `use_default=false` 照过
   （openpyxl 英文错）、重名表照生成、超限 facts 的 ok
   verdict 照生成。现 verdict 与 staged facts 精确对账
   （use_default/final_code/唯一码/表名合法/行列限额/
   pdf/pptx/count 限额与提取错误标记），垃圾中性拒绝；
   TS 核心仍是限额权威，对账只拒自相矛盾的 ok。
2. bogus extraction refusal 崩 KeyError：refusal 指名
   不存在的提取阶段。现中性 ValueError。
3. 网关 500：space_id 带空格 ValueError 路由未接；
   容器标题/单元格 TypeError 回放未接。现 space 400、
   TypeError 中性 400 不回吐内部细节。

验证：守卫先红后绿 4 passed；窄回归守卫 b/c+dual
limits+pdf-check 20 passed / 4 红为本机缺 reportlab/pptx
既有环境，stash 对照同红（`--noconftest` 高载标注，
终态以 CI 为准）；合法真 TS xlsx 生成通、重名 refusal
文案不变；ruff F,E9 净。

存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 reportlab/pptx 渲染、真账号。
