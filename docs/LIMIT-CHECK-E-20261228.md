# LIMIT-CHECK-E 2026-12-28

限额残留新形状；首批/b/c/d 已判定面未重做，e 首派停线未做、本批续做。
判定仍归唯一权威 `src/common/limit_value.py`，影子/拆分 secret 委托
grant 权威，不另立副本。24 家嘲讽常开到变态真狠，本批还账点：
限额换个数字/身份拼写就是第二份，纯判定还能崩。

## 真缺陷与修复
1. token limit 上标数字 `"²"` 的 `isdigit()` 为真、`int()` 崩纯判定；
   全角/阿拉伯数字、`+5`、`030` 照收。现只认规范 ASCII 数字。
2. rate key 百分号编码/PUA/未分配/行首组合标记/ADS/边缘双冒号/
   保留占位/拆分 secret（`s@k-`/`ghp/.`）照作第二桶。现拒绝；
   复合键 `user:alice:api`、端点 `/api/v1`、模型 `llama3:8b`、
   café、裸 `%` 保留。
3. quota owner 百分号编码/PUA 照作第二属主。现拒绝；`system`、café 保留。
4. quota purpose 分隔拆分 secret（`s.k-`/`s@k-`/`ghp/.`）与 PUA/
   行首标记照骑。现 grant 权威判定，中文保留。
5. allocation id 边缘标点（`.alice`/`alice.`/`-alice`）与双点
   照作第二 id。现须首尾字母数字、无双点。

## 验证
守卫 `tests/test_limit_check_e_20261228.py` 先红 5 后绿 5 passed；
窄回归 limit 首批/d/cap-c/e 21 passed，limit 20261227/b/c +
quota-c + ratelimit 26 passed/1 红（稀疏环境缺 tenacity 基线，
`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：影子数字 token limit、编码/PUA/ADS rate key 与 quota
owner、边缘标点 allocation id 今后拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
