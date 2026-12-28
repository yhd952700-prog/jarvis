# DEPARTMENT-CHECK 20261228

部门残留双判定核查。space/company/org/member 已判定面
未重做；探针只临时目录先实证全中。判定归唯一权威
`src/common/space_value.py:department_or_none`，
`profile_value.registry_or_none("department")` 只委托
消费，不另立副本。24 家嘲讽常开，本批还账点：部门
换个拼写就是第二个部门，还能把绑定打崩。

## 真缺陷与修复
registry 部门此前豁免全部身份面，只过单行+精确
secret 扫描，与绑定面 `department_or_none` 两套判定：
1. 保留占位 `null`/`undefined`/`n/a`/`global_legacy`/
   `__unassigned__`、命名空间 `agent:`/`space:`/
   `human:`/`role:`/`agent.`/`agent;`、编码
   `%3a`/`%2e%2e` 照落 Bot 行，随后
   `_sync_bot_binding -> bind_bot` 同值拒绝抛未捕获
   ValueError（Bot 已存后 500）。现拒绝。
2. 行首组合标记、私用区/未分配/包围标记、混合同形、
   全标点拆分 secret、边缘 ZWNJ 照骑部门。现拒绝；
   café/中文/`Team: Alpha`/`R&D 部` 保留。
3. 全角部门原样存，与规范拼写并存两部门，部门共享
   记忆 exact equality 分裂。现 NFKC 规范为一身份。

registry cap 100、exact-str、原始填充面不变；存量
坏行读面清洗（registry_or_empty 读 ""），不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮）。

## 验证
守卫 `tests/test_department_check_20261228.py` 先红 3
后绿 4；窄回归 department+profile+space b/c+company
c/d 35 passed（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 净；tests 零删除。
未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号。
