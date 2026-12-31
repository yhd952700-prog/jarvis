# DRILL-CHECK-F 20261228

演练残留新形状；drill a-e、simulation a-f、chaos a-e
已判定面未重做。探针只临时目录先实证全中。判定仍归唯一
权威 `src/common/restore_value.py` +
`src/common/simulation_value.py`（明文字段委托 privacy、
影子词委托 retention、joined-secret 委托 simulation，
无第二判定）。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. 同义词/leet 敏感键本身（`session_token` / `p@ssword` /
   `passw0rd` / `s3cret` / `api-k3y` / `t0ken` 带普通值）
   照骑演练记录、证据顶层/check/嵌套，leet 键照骑 chaos
   evidence。现委托 privacy `_is_plaintext_field` 拒绝；
   `author` / `token_count` / `country_code` 保留。
2. 变体分隔同义词 secret 文本（`magic•link <value>` /
   `invite⁄code <value>`）照骑演练 message 与证据 detail，
   chaos 面早已拒绝。现 joined-secret 委托 simulation
   同判；password manager 散文保留。
3. leet 影子已知键（`0k` / `st4tus` / `ch3cks` /
   `v3rdict` / `r3sult` = failed）旁通过 checks 照读通过，
   check 内 `0k`=False 同样。现影子词委托 retention 拒绝。
4. leet 重复 check 名（`4uthor` 旁 `author`）算两个通过
   check。现一身份去重拒绝。

## 验证
守卫 `tests/test_drill_check_f_20261228.py` 先红 4 后绿 4；
窄回归 drill c/d/e/f + chaos-e + simulation-f +
restore-j 36 passed，drill a/b + chaos-c + simulation-e +
backup-i + restore-i 32 passed/1 红（稀疏树缺 sidecar
基线，`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：上述
拼写今后拒绝。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号恢复。
