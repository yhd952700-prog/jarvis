# PRINCIPAL-CHECK-L 20261228

主体残留命名空间/Windows 别名/私用未分配/分隔 secret/边缘 joiner；
principal 首批/b/e/f/g/h/j、approval/consent 已判定面未重做，探针只
临时目录先实证全中。判定仍归唯一权威 `src/common/principal_names.py`，
Windows 茎判定委托 path 权威，approval 面删重复保留表改委托
`reserved_principal_identity`，不另立副本。

## 真缺陷与修复
1. 命名空间第二身份：`agent:`/`bot:`/`space:`/`owner:`/`system:`/
   `company:`/`user:`/`admin:`（含全角、`human/alice` 分隔拼写）照作
   主体与裸名并存——审批/预算/成员面早已拒绝，基础权威却接受。现拒绝；
   `human:alice` 仍归一 alice，`humanity:alice` 冒号名保留（h 定版）。
2. Windows 别名/路径身份：`CON`/`con.txt`/`nul`/`COM1`/`lpt9.log`、
   尾点 `alice.`、斜杠 `a/b`/`../alice` 照骑。现拒绝；`CON corp`/
   `console`/`auxiliary`/`1.0`/邮箱/空格名/café/中文保留。
3. 私用区/未分配码点与边缘 joiner：Co/Cn、首尾 ZWNJ/ZWJ 照骑作影子
   后缀。现拒绝；内部 ZWNJ 合法名保留。
4. 分隔拆分 secret：点/下划线/中点拼写（`sk-.`、`s.k-`、`sk_-`、
   `sk·-`、`ghp/.`+token）绕过斜杠扫描。现删分隔、折叠 `-`/`_`、
   分隔串折一形同判。

## 验证
守卫 `tests/test_principal_check_l_20261228.py` 先红 4 后绿 5 passed；
窄回归 principal/approval 抽出 88 passed/4 红（3 红 stash 实证基线/
稀疏抽出问题，1 红 h 冒号名已批内修正后绿，`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：命名空间/别名主体身份今后拒绝，存量此类行读面跳过。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
