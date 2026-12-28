# COMPANY-CHECK-D 20261228

公司残留分隔符/编码命名空间、PUA 布局/路径、同义词归属
形状核查。首批/b/c、space/tenant/isolation 已判定面未
重做；探针只临时目录先实证全中。判定归唯一权威
`src/common/space_value.py`（命名空间词干委托
principal_names、编码判定委托 grant 权威），
`company_space/store.py` 只消费。24 家嘲讽常开，本批还账
点：公司属主换个分隔符就是第二个人。

## 真缺陷与修复
1. 分隔符/编码命名空间 owner：`agent.alice`/`agent;alice`/
   `agent@alice`/`agent%3Aalice`/`human.alice` 照建影子
   公司，与裸 owner 并存。现拒绝；`agent-alice`、
   `alice smith`、邮箱、café 保留。
2. 命名空间标签/id：`agent:alice`/`space:acme` 照作公司
   名/部门，`agent.alice` 照作 id。现拒绝；`Team Alpha`、
   `Space X`、`space-a` 保留。
3. PUA/未分配字形：私用区/未分配码点照骑布局文本与
   文件路径，manifest 双胞胎并存。现拒绝整份布局/路径；
   café 路径保留。
4. 公司同义词归属键：`firm_id`/`enterprise_id`/`corp_id`/
   `division_id` 等读无 Space 全局。现整份 meta 拒绝；
   规范 `space_id` 保留。

## 验证
守卫 `tests/test_company_check_d_20261228.py` 先红 5 后绿
5 passed；窄回归 company/space 各批（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：分隔符/编码命名空间
owner、命名空间公司名/部门、PUA 布局/路径今后拒绝，
存量此类行读面跳过。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
