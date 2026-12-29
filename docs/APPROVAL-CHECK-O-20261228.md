# APPROVAL-CHECK-O 2026-12-28

审批残留新形状；approval a-n 已判定面未重做，探针只临时目录
假值先实证全中。判定仍归唯一权威
`src/common/approval_value.py`（PII 委托 redaction
`pii_violations`、覆盖线委托 principal
`overlay_mark_refused`、影子键委托 catalog
`decoded_squashed_key`，不另立副本）。24 家嘲讽按 Hughes 令
常开到变态真狠，本批还账点：标注 PII 照骑审批文本、包裹/
leet 终态读未知复活、leet 影子键第二账本。

## 真缺陷与修复

1. **标注 PII 照骑文本面**：身份证号/手机号/voter id/取件码/
   银行卡号标注值照骑 subject/action/targets/clean stored/
   presentation/decision extra/scope kind/rule title，进审计、
   推送标题与执行载荷，permission/auth/identity 文本面早已
   拒绝。现 `_pii_text` 委托 redaction 权威同判文本面；password manager、token count 散文保留。
2. **包裹/leet 词表读未知**：`[rejected]`/`approved。`/
   `appr0ved` status 读未知（存量终态跌回 pending），
   `[HIGH]`/`h1gh` risk、`[executed]`/`ex3cuted` workflow
   终态读空。现 `_decoded_vocab` 包裹/变体尾剥离 + leet
   折叠读真词，垃圾仍未知。
3. **覆盖线/尾变体点身份**：`a\u0336lice`、`alice\u2022`、
   `alice\u00b7` 照作 identity/space/approval/exact token 与
   裸名并存。现委托 principal 覆盖线权威 + 尾变体点拒绝；
   mary-ann/alice.bob/café/AT&T 保留。
4. **leet 影子/保留键**：`c0nsumed` 旁 consumed、`am0unt_cap`
   旁 amount_cap、`spac3_id` 旁 space_id 第二账本照骑；
   decision `t1tle`/`operat10n` 保留键、`c0unt` 旁 count
   重复键照进执行载荷。现影子键双候选判定（原拼写 + leet
   折叠，编码键数字不误伤），decision 规范键 leet 折叠。
5. **规则 targets 垃圾前缀**：10001 条垃圾行吃光 10000 扫描，
   真 target 消失。现宽扫 100000 收集判定行至帽。

## 验证

守卫 `tests/test_approval_check_o_20261228.py` 先红 5 后绿 5。
窄回归 approval a-o + binding/sweep2/reversibility
（`--noconftest` 高载标注，终态以 CI 为准）：首跑稀疏树缺
sidecar 红 16 + error 8，补 sidecar 后失败集 33 passed；
其余 44+9 passed。ruff F,E9 净。premerge 脚本不在稀疏树
未跑如实。tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：标注 PII 审批文本今后
拒绝，包裹/leet status/risk/workflow 今后读真词，覆盖线/
尾变体点身份与 leet 影子/保留键今后拒绝。如实未验：CI
终态、全量 conftest、常驻旧树、Windows 真机、真账号。
