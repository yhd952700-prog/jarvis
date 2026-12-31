# COMPANY-CHECK-B 20261227

公司残留影子/隐形/一致性形状核查。首批（办公室行/布局 verdict/
expected_version、员工绑定、文件空间映射、模块助手 meta）与
space-check-b（影子身份/evil 行/办公室布局读面/文件映射路径）
已判定面未重做；探针只临时目录先实证全中。判定归唯一权威
`src/common/space_value.py`（同形判定委托 mcp classify 权威），
`company_space/store.py` 只消费。

## 真缺陷与修复
1. 同形公司名绕判重：西里尔/全角/组合标记拼写的同名公司同
   owner 照建影子公司。现 `company_name_key` 同判（Café/Cafe
   同名），存量影子行判重同收敛；展示名不改写。
2. 影子禁止键/secret 布局落库：`employee`+ZWSP/全角/同形/
   空格拼写绕布局禁止表，空格拆分 secret 与隐形文本照进
   style/zones，落库后读面整份布局读空。现禁止键影子同判，
   写面与读面同判定（secret/隐形/深嵌套/evil 子类拒绝，
   返回清洗深拷贝不别名）；深嵌套有界拒绝不递归崩，
   theme/scale evil 子类钩子不跑（scale=None TypeError 与
   字符串 scale 旧契约保留）。
3. 影子归属键绕过：`space_id`+ZWSP/大写拼写读作无 Space
   全局放行，影子 company_id/agent_id 照过，evil dict get
   钩子抛 secret。现 `ownership_meta_view` exact 键视图，
   影子归属键整份拒绝。
4. 垃圾绑定堵删公司：垃圾 bot 绑定行列表读无员工、删公司
   却永久拒绝。现只有规范绑定堵删，垃圾行随公司级联删。
5. ensure actor 冒充 system：保留/secret actor 审计落
   "system"。现与 update 同判拒绝，空 actor 仍 system。
6. 模板容器崩：list 模板 unhashable 原始 TypeError。现
   exact str 才判，未知模板统一 ValueError。

## 验证
守卫 `tests/test_company_check_b_20261227.py` 先红后绿 6 passed；
窄回归 company_office+company_space 11 passed、dual office
layout+守卫 10 passed（`--noconftest` 高载标注，终态以 CI
为准；既有测试抽临时目录跑，稀疏树未改共享配置）；
ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据；删公司级联垃圾绑定除外，那是用户删
公司本身）。如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
