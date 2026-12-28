# LABEL-CHECK-F 2026-12-28

标签核查续批 f：唯一权威 `src/common/catalog_value.py`
`label_or_none`，不另立副本。探针只临时目录先实证。
24 家嘲讽常开到他们嘲我们变态真狠，本批还账点：
标点拆分 secret、穿越段、实体编码、$ 设备、包裹保留字。

## 真缺陷与修复

1. **标点拆分 secret**：`s,k-`/`ghp,`/`sk;`/`s(k-` 等
   标点拆分拼写照骑，catalog 本地分隔表弱于 grant
   权威。现委托 grant `_split_secret`（全标点折叠），
   本地弱表副本删除；下划线变体 `s_k-` 另判
   （catalog-check-g 契约保留）。
2. **穿越/空段/驱动/UNC**：`../alice`、`alice/../bob`、
   `alice//bob`、`/alice`、`alice/`、`c:/alice`、
   `\\server\share` 照骑。现拒绝；`a/b`、`and/or`、
   `docs/guide: intro`、`llama3:8b` 保留。
3. **实体/转义编码影子**：`&#97;lice`、`alice&amp;bob`、
   `\u0061lice`、`\x61lice` 解码即裸标签照骑。现拒绝；
   `rock & roll`、`100% coverage` 保留。
4. **Windows $ 设备/ADS 扩展名**：`conin$`/`conout$`/
   `clock$`/`alice:ads.txt` 照骑。现拒绝；
   `console`/`read:docs` 保留。
5. **标点包裹保留字**：`(null)`/`[agent:alice]`/`(con)`
   照骑，裸拼写早已拒绝。现剥包裹标点后委托
   principal/path 权威判定；`[draft] report`、
   `(usd) price`、`(null) corp`、`__init__`、
   `--flag--` 保留。自由文本面不变。

## 验证

守卫 `tests/test_label_check_f_20261228.py` 先红 5 后绿
5 passed；窄回归 label 首批/d/e/f + catalog
首批/b/c/d/e/f/g **48 passed**（`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本
不在稀疏树未跑如实；tests 零删除。

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：标点拆 secret、
穿越/空段、实体/转义编码、$ 设备、包裹保留字标签
今后拒绝，存量此类行读面跳过。
未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号。
