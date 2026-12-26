# ANCHOR-CHECK 2026-12-26 锚点核查

基线 integration `278e51a2a`。范围全仓 markdown 716 份（登记后 717），带 `#` 片段链接 496 条：同文件 296、跨文件 196、外部 2（只登记不探活）、空片段 2。代码块/代码段内示例排除。锚点按 GitHub 标题 slug 规则核（小写、去标点、空格转连字符、重名 -1/-2），`#L<n>` 行号锚按目标文件行数核。

## 真缺陷 13 处（守卫先红 1 failed）

- 标题改名/ slug 算错 6：MASTER-TASK-LEDGER §11.2 锚多一连字符、DELIVERY-CHECKLIST §7.2 锚指向旧标题（2 处引用）、saga 目录「在 Jarvis AI OS 中」旧名、multi_agent「黑板模式」应为「黑板模式详解」（2 处）。
- 目录死条目 2：api-rate-optimization / caching-strategies 目录列「Python 实现示例」，正文无此节，删目录行不造假节。
- 无目标锚 1：skills/config-health 指向不存在的 `#pretooluse-cost-opt-in`，去链接、成本说明本就在上文。
- 行号锚越界 4：archive/Y1_AUDIT_REPORTS 三处 `app.py#L95/L367/L380`（现文件 86 行，历史行号去链接保留标签）；audit-api-contract `_enforcement.py#L201-L218`（现 205 行，`describe()` 在 L188，改 L188-L205）。

其余 `#L` 行号锚 18 处在目标行数内，保留。非 markdown 目标片段 164 条中行号锚同规则核，越界即上列 4 处。

## 修复与守卫

- 上列 13 处全修，形状/内容口径不动。
- 守卫 `tests/test_anchor_check_20261226.py`：全仓 markdown 锚点必须可达、行号锚不越界；缺文件归 doc-check 守卫管，不重复。先红后绿，含 doc-check 共 3 passed（`--noconftest`，主机高载如实标注，终态以 CI 为准）。
