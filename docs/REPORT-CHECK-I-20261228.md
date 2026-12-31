# REPORT-CHECK-I 2026-12-28

报告残留新形状续批 i。report a-h 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/report_value.py`（编码 secret 委托 distill 权威 `secret_shaped`，verdict summary 一致性委托 `judged_summary_agg`）。24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：编码 secret 照骑报告、summary 不可能界、verdict summary 不对账、markdown 自动链接/裸 HTML、身份注入拼写。

## 真缺陷与修复
1. **编码 secret 照骑**：`&#115;k-…`/`&#x73;k-…`/`%73k-…` 照进 report_text/cell/title，distill/trello 早已拒绝。现委托 distill `secret_shaped`（解码副本同判）；`100% coverage`、`fish &amp; chips` 保留。
2. **身份注入/不可见影子**：`alice;bob`/`alice|bob`/`alice<bob`/`alice?x=1`/`alice#frag`/`alice,bob` 与变体选择符/CGJ 填充（alice+U+FE0F/U+034F）照作第二身份。现拒绝；email/点式/冒号/café ★ 保留。ci39 点式 principal 收紧后 `jarvis.memory` 为保留系统命名空间，h 守卫配套改保留例 `memory.search` 并加拒绝断言，未降断言。
3. **markdown 自动链接/裸 HTML**：`<https://evil.example>`、`<script>`、实体在 markdown 面渲染活链接/HTML。现转义 `<>&`。
4. **summary 不可能界**：count=2/min=0/max=100/sum=150/avg=75 照过（真 sum 只能 100）。现有限界 `(count-1)*min+max <= sum <= min+(count-1)*max`。
5. **verdict summary 只判形状**：min>max、NaN avg  beside 有限 sum、不可能界照骑判定动作。现委托 `judged_summary_agg` 同一一致性权威。

## 验证
守卫 `tests/test_report_check_i_20261228.py` 先红 5 后绿 5；窄回归 report a-i 57 passed、aggregate-d+distill-b+kpi-b 18 passed/1 红（稀疏树缺 `error_types` 基线，非本批）（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：编码 secret 形文字今后读空，含 `;|<>?#,`/变体选择符的报告身份拒绝，markdown 面 `<>&` 转义，不可能 summary 拒绝。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
