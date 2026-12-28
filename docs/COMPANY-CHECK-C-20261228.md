# COMPANY-CHECK-C 20261228

公司残留保留占位/同形形状核查。首批/b、space-check a–c
已判定面未重做；探针只临时目录先实证全中。判定归唯一权威
`src/common/space_value.py`（保留/同形判定委托 session
权威），`company_space/store.py` 只消费。

## 真缺陷与修复
1. 保留占位公司名照骑：`null`/`none`/`undefined`/`n/a`
   （含全角/大小写）、`global_legacy`、`role:admin` 照建
   公司、照改名，读面照回。现 `_label_judged` 保留/同形
   拒绝；`Acme`/`café 团队`/`null corp` 保留。
2. 保留/同形 owner 影子公司：owner `null`、西里尔同形
   `аlice` 照建公司，与真 owner 并存。现
   `company_owner_or_none` 写面（create）与读面
   （`_canonical_owner`）同判拒绝，存量行读面跳过不回写。
3. 保留部门照骑：绑定部门 `null`/`undefined` 照落照回。
   现部门判定同拒，`工程部` 保留。

## 验证
守卫 `tests/test_company_check_c_20261228.py` 先红 4 后绿
4 passed；窄回归 company/space 各批 32 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9
净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：保留占位名/部门与
保留/同形 owner 今后拒绝。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
