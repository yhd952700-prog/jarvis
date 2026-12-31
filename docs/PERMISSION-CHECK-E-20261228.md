# PERMISSION-CHECK-E 2026-12-28

权限残留影子保留/evil 写面/嵌套自报/无界集合形状；
permission 本体（20261226）、runtime 工具闸（20261227）、
grant a-i 已判定面未重做，探针只临时目录先实证全中。
判定归唯一权威 `src/common/permission_value.py` /
`src/common/reserved_boundary.py`，影子折叠委托
principal 唯一权威，不另立副本；service 重复
normalize_operation 已删、委托保留边界权威。

## 真缺陷与修复
1. **影子保留操作绕 Hughes 审批**：`ｐayment`/`pаyment`/
   `ＰＡＹＭＥＮＴ`/`make_ｐayment` 在 evaluate 读非保留，
   granted+auto_all 直接放行不建单。现保留边界
   normalize/scan 影子折叠一身份，中文别名保留，
   容器不 repr 成操作，扫描 exact 容器/字符串有界。
2. **嵌套自报藏保留声明**：`operation_type=[["payment"]]`
   降级 call_tool、`{"a":{"b":"payment"}}` 降级 a；
   全角工具名 `ｐay_invoice` 保留扫描漏判。现
   declared_operation_texts 有界递归收集，工具名全角
   折叠一身份、混排同形拒绝。
3. **evil 写面伪造授权**：dict 子类 items() 钩子在
   validate_grants 伪造 granted、validate_rules 伪造
   delete:auto；未知类别/决定错误回显垃圾/secret 键。
   现 exact 容器/字符串、有界、错误不回显原值；
   evaluate/create 类别/动作/操作错误同口径。
4. **Windows 别名/同形第二身份**：`CON`/`con.txt`/`nul`/
   `COM1`/`alice.`/`../alice` 照作 permission id；
   混排同形照作 profile/policy 名。现拒绝，café/中文/
   纯西里尔名/`vault/entry` 资源形保留。
5. **无界 id 集合扫描**：agent/claim id 集合整段扫描，
   claim 去重 O(n²)。现扫描上限 10000、集合去重。

## 验证
守卫 `tests/test_permission_check_e_20261228.py` 先红 5
后绿 5 passed；窄回归 permission 三批+expires+grant
h/i 36 passed，permission_center 23 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff
F,E9 净；premerge 脚本不在稀疏树未跑如实；tests
零删除。

## 残留/部署
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：影子保留拼写今后
按保留边界建单，Windows 别名 id、evil 容器写面今后
拒绝，id 集合超 10000 条截断扫描。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
