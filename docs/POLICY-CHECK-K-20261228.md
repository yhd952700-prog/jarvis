# POLICY-CHECK-K 2026-12-28

政策残留新形状；policy a–j 已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/policy_value.py`（secret 委托 compliance
joined-secret、变体委托 catalog、影子键委托 catalog
`decoded_squashed_key`、同形委托 path、覆盖线委托 principal、
leet 键委托 privacy，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复

1. **同义词 secret 照骑**：`magic_link <v>` / `invite_code <v>` /
   `reset_code <v>` / `verification_code 123456` /
   `session_token <v>` 照骑 text/single/exact/bounded。
   现委托 compliance joined-secret 权威拒绝；
   `password manager` / `token count is 3` 散文保留。
2. **变体/QP/同形身份第二账本**：`alice•bob` / `agent∶alice` /
   `alice⁄bob` / `alice⧵bob` / `«alice»` / `alice。` /
   `alice=20bob` / `=61lice` / IPA·Cyrillic·小大写同形混 ASCII /
   组合覆盖线照作 claim/scope 与裸名并存；全角 `ＡＤＭＩＮ`
   读第二 claim。现委托 catalog/path/principal 权威拒绝，
   claim NFKC+casefold、scope NFKC 归一；
   `read:write` / `svc.*` / `*` / `AT&T` / café 保留。
3. **垃圾前缀藏真条目**：10001 条垃圾行吃光 10000 扫描帽，
   真 claim/scope/entry/prefix 消失。现宽扫 100000 收集判定行至帽。
4. **bounded 影子/leet 键**：`enabled。` / `[enabled]` /
   `enabl=65d` / `=61` 旁 exact 第二身份，`p@ssword` 键照骑。
   现键身份委托 catalog `decoded_squashed_key`，leet 键委托
   privacy 明文字段权威；`token_count` / `country_code` 保留。
5. **变体路径分隔符**：`src⧸security` / `src⧵security` /
   `src․security` / `C∶windows` / `src=2fsecurity` /
   `src・security` 读不同前缀。现委托 catalog 编码变体权威
   + 变体分隔符表拒绝，`path_key` 同折叠变体斜杠/点/冒号。

## 验证

守卫 `tests/test_policy_check_k_20261228.py` 先红 4 后绿 4；
窄回归 policy k/j/h/g/guards/dot-path 49 passed，
f/e/d/c/b/b2 30 passed + 5 红（稀疏树缺 sidecar，补 sidecar
后 b 批 7 passed 全绿）；`--noconftest` 高载标注，终态以 CI 为准；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
properties 面缺 hypothesis 环境基线未跑。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：同义词 secret 文本、变体/QP/同形
claim/scope、影子/leet bounded 键、变体分隔符路径今后拒绝，
全角 claim/scope 今后归一。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
