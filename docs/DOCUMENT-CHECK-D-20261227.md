# DOCUMENT-CHECK-D 20261227

范围：文档残留面续批 d。document a/b/c、pdf limits 已判定
面未重做，探针只临时目录实证。

真缺陷与修复（判定扩唯一权威 `src/common/document_value.py`）：
1. XLSX 大小写重名/保留表名假成功：Data/data、sheet2 与
   默认 Sheet2、History、首尾撇号表名照生成，Excel 打开
   报损坏。现表名 code 事实 casefold、坏字符事实含
   History/撇号边缘，TS 核心重名/不合法门真触发，真 TS
   oneshot 实证拒绝、正常表通过。
2. judge() 垃圾 Space 静默降 global_legacy：容器/数字/
   带空格/超长 space 照走全局桶。现显式未绑定（None/空）
   才走 global，垃圾 fail-closed 合同错零调用。
3. refusal secret 骑行：未知/secret 形态 reason、secret
   形态 message 原样进异常。现 reason 只认 TS 核心真集、
   secret 形态 message/name 中性，known reason 不变。
4. 知识 status() 垃圾形状崩/骑行：容器 provider/model/
   backend/count/meta、混合类型 dims、list meta 崩
   （违 never-raises），local_fallback="false" 读真。
   现 exact 文本/计数/dims/meta/旗标判定，secret 不骑行。
5. 网关内层无界：xlsx 20 万行/50 万字单元格、pptx
   20 万要点照收进提取才等 TS 门。现网关内层有界
   （5000 行/64 列/5000 字、50 要点/5000 字），垃圾
   形状仍交生成判定回 400，不在 validator 崩。

验证：守卫先红 5 后绿 5；窄回归 document b/c/d+guards+
pdf+dual limits+documents 33 passed / 8 红为本机缺
reportlab/pptx 既有环境，stash 对照同 8 红（`--noconftest`
高载标注，终态以 CI 为准）；knowledge 守卫 9 passed；
真 TS xlsx 重名/History 拒绝、正常通过；ruff F,E9 净。

存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 reportlab/pptx 渲染、真账号。
