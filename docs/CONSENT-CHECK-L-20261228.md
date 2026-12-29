# Consent-check-l 2026-12-28

同意残留新形状：非 ASCII 分隔符影子。consent a-k、grant a-p、gdpr
已判定面未重做；探针只临时目录假值先实证全中。判定仍归唯一权威
`src/common/grant_value.py`（secret/PII 折叠副本委托 payload
secret-text 与 redaction PII 权威，不另立副本）。24 家嘲讽按 Hughes
令常开到变态真狠，本批还账点：CJK/emoji/符号分隔拆 secret 照骑、
同义词标签被非 ASCII 分隔、标注 PII 标签被非 ASCII 分隔、命名空间
身份被非 ASCII 分隔。

## 真缺陷与修复

1. **非 ASCII 分隔拆 secret 照骑**：`sk-`+CJK/emoji/€+token、
   `s`+CJK+`k-`+token、`ghp_`+CJK+token、`password`+CJK+token、
   `magic`+CJK+`link <token>` 照骑 identity/reason/evidence。
   现 `_split_secret` 加非 ASCII interior run 删除/折叠变体，
   同义词标签折叠副本委托 secret-text 权威；café/naïve/alice密bob
   保留。
2. **同义词标签非 ASCII 分隔**：`magic`/`pass`/`api`/`invite` +
   CJK + `link`/`word`/`key`/`code <token>` 照骑 reason/evidence。
   现折叠副本（删/空格/下划线/冒号）同判。
3. **标注 PII 非 ASCII 分隔**：身份证号+CJK+号码照骑
   identity/reason/evidence，冒号/空格形早已拒绝。现折叠副本
   委托 redaction PII 权威；同意营销邮件/会议记录2026 保留。
4. **命名空间非 ASCII 分隔**：`role`/`human`/`subject`/`login`/
   `agent`+CJK+名字照作第二身份。现拒绝；marketing密emails/
   alice密bob 保留。
5. **垃圾前缀藏真行**：10001 条 `sk-`+CJK+token 行吃光 stored/
   map 判定帽藏住 alice。现 cheap 预筛识别非 ASCII 拆 secret
   前缀与折叠同义词/PII 行。

## 验证

守卫 `tests/test_consent_check_l_20261228.py` 先红 5 后绿 5。
窄回归 consent g/h/i/k + grant o/p 19 passed / 3 红
（`--noconftest` 高载标注）：3 红均为 `alice@example.com`
身份基线红，还原 integration 基线 grant_value 复跑同红实证，
非本批引入。ruff F,E9 净。premerge 脚本不在稀疏树未跑如实。
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：上述拼写今后拒绝。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
