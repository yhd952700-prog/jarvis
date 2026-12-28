# LABEL-CHECK-D 2026-12-28

标签核查续批 d：唯一权威 `src/common/catalog_value.py`
`label_or_none`，不另立副本。探针只临时目录先实证。

## 真缺陷与修复

1. **保留占位照骑**：`null`/`none`/`undefined`/`n/a`
   （含全角/大小写）、`global_legacy`、`__unassigned__`、
   `role:admin`、`principal:alice` 照作目录标签
   （model/provider/owner 面）。现整标签影子折叠判定拒绝；
   `null corp`、`none of the above`、`team: alpha` 保留。
2. **joiner/隐形影子**：边缘或空格/标点旁 ZWNJ/ZWJ、
   包围标记（U+20D0–U+20F0/Me）、私用区（Co）、未分配
   码点（Cn）照骑。现拒绝；既有内嵌 joiner 合法面
   （`a‍b`、`name‌part`，catalog-check e/f）、波斯语
   ZWNJ、emoji ZWJ 保留。
3. **分隔拆分 secret**：`sk-.AAA`、`sk/-AAA`、`s.k-AAA`、
   `sk·-AAA`、`ghp/.AAA` 照骑（此前只紧凑空格与 `|`）。
   现分隔符删除/折叠为 `-`/`_` 三形同判；
   `docs/guide: intro`、`gpt-4.1`、`my_api_key_v2` 保留。

## 验证

守卫 `tests/test_label_check_d_20261228.py` 先红 3 后绿
4 passed；窄回归 catalog 首批/b/c/d/e/f + label 首批
30 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树内未跑如实；
tests 零删除。

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：保留占位/边缘 joiner/私用/
未分配标签今后拒绝。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
