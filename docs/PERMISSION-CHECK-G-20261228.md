# PERMISSION-CHECK-G 2026-12-28

权限残留冒号/编码/行首标记影子身份、bot: 裸 id 别名、
命名空间分隔符第二身份；permission 本体、runtime 工具闸、
e 批影子保留/嵌套自报/evil/Windows 别名/无界扫描已判定面
未重做，探针只临时目录先实证全中。判定归唯一权威
`src/common/permission_value.py`，冒号/编码/行首标记委托
grant 权威、命名空间词干委托 principal_names，不另立副本。
24 家嘲讽常开，本批还账点：权限身份换个冒号/编码拼写
就是第二个人。grant-h 已定版影子 granted 折叠同一授权
不改（批内试改被旧守卫纠正，已撤回）。

## 真缺陷与修复
1. **冒号/编码/行首标记影子身份**：`CON:ads`/`alice:ads`/
   `alice::$DATA`/`a::b`/边缘冒号、`alice%3aads`/
   `%2e%2e%2falice`/`alice%00bob`/`human%3aalice`、
   行首组合标记+alice 照作 id/actor/profile-policy 名与
   裸名并存，`pay:ads`/`pay%5finvoice`/行首标记照作
   工具名，行首标记照骑 title/detail。现拒绝；
   `llama3:8b`/`vault/entry`/café/Alice Smith/
   `100% coverage`/`fs.read` 保留。
2. **bot: 裸 id 未按 id 判定**：`bot:CON`/`bot:con.txt`/
   `bot:../alice`/`bot:a/b`/`bot:alice.`/`bot:alice:ads`/
   `bot:alice smith`/`bot:agent.alice`/编码/行首标记
   照骑 actor 面，与真 bot 并存。现裸段按 id_or_none
   + alias 判定；`bot:alice`/`bot:agent-1`/`system` 保留。
3. **命名空间分隔符第二身份**：`agent.alice`/
   `agent;alice`/`agent@alice`/`human.alice`/`space.alice`
   照作 id/actor/名。现拒绝；自然连字符/下划线 id
   （`agent-alice`/`agent_alice`）、邮箱、`team-lead` 保留。

## 验证
守卫 `tests/test_permission_check_g_20261228.py` 先红 4
后绿 4；窄回归 permission 三批+expires+ci35 40 passed，
permission_center+grant h/i/j 34 passed/1 红（grant-h
定版影子 granted，批内撤回该改动后 grant-h 复绿，
合跑 7 passed），`--noconftest` 高载标注，终态以 CI
为准；ruff F,E9 净；premerge 脚本不在树内未跑如实；
tests 零删除（仅新增守卫）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：冒号/编码/行首标记/
命名空间分隔符权限身份与 bot: 别名今后拒绝，存量此类行
读无效。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
