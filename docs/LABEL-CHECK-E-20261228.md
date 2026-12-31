# LABEL-CHECK-E 2026-12-28

标签核查续批 e：唯一权威 `src/common/catalog_value.py`
`label_or_none`，不另立副本。探针只临时目录先实证。
24 家嘲讽常开到他们嘲我们变态真狠，本批还账点：
目录标签换个命名空间/Windows/编码拼写就是第二个身份。

## 真缺陷与修复

1. **命名空间第二身份**：`agent:alice`/`human/alice`/
   `agent.alice`/`agent;alice`/`agent@alice`/`bot:alice`/
   `owner:alice`/`system:alice`/`space:acme`/`company:acme`/
   `user:alice`/`admin:alice`/`session:abc`/`device:abc`/
   `team:alpha` 照作目录标签（model/provider/owner 面）
   与裸标签并存，principal 面早已拒绝。现委托唯一权威
   `principal_names.reserved_principal_identity` 判定，
   本地保留占位/role: 表副本已删除；`llama3:8b`、
   `read:docs`、`agent@alice.example`、`docs/guide: intro`
   保留。`team: alpha` 按 principal 权威命名空间改判
   拒绝（d 批守卫配套更新）。
2. **Windows 别名/ADS**：`CON`/`con.txt`/`nul`/`COM1`/
   `lpt9.log`/`aux`/`progra~1`/`alice.`/`alice:ads`/
   `alice::$DATA`/边缘冒号照骑。现委托 path 权威
   `_windows_alias_stem` 判定；`console`/`auxiliary`/
   `mary-ann`/`gpt-4.1` 保留。
3. **百分号编码影子**：`alice%3aads`/`%61lice`/
   `alice%20bob`/`pay%5finvoice`/编码 secret 前缀照骑。
   现任一有效 `%XX` 拒绝；`100% coverage`/`50% off` 保留。

自由文本面（`allow_reserved=True`）保持普通词判定不变。

## 验证

守卫 `tests/test_label_check_e_20261228.py` 先红 3 后绿
4 passed；窄回归 catalog 首批/b/c/d/e/f/g + label
首批/d/e **43 passed**（`--noconftest` 高载标注，终态
以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树
未跑如实；tests 零删除（d 批一处 keep 改判配套更新）。

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：命名空间/Windows
别名/编码目录标签今后拒绝，存量此类行读面跳过。
未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号。
