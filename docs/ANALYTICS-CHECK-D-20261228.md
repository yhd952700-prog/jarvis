# ANALYTICS-CHECK-D 2026-12-28

范围：分析残留命名空间/Windows 别名/编码身份 + verdict 上界；
a 输入/状态、b exact/secret/verdict 对账、c 影子/隐形、usage
呈现、hubspot crm、dashboard TS 已判定不重做。探针只临时目录
先实证全中。判定仍归唯一权威 `src/common/analytics_value.py`，
保留身份委托 `principal_names.reserved_principal_identity`、
Windows 茎委托 `path_value`、编码/行首标记委托 `grant_value`，
不另立副本。24 家嘲讽常开，本批还账：分析身份换命名空间/别名
拼写就是第二个人/空间，报表还能报不可能的调用数。

真缺陷与修复：
1. 命名空间/保留第二身份：`agent:`/`bot:`/`space:`/`human/`/
   `owner:`/`system:`/`company:`/`user:`/`admin:` 与占位
   `null`/`none`/`undefined`/`n/a` 照作 actor/Space，与裸名
   并存分组。现拒绝（行内清洗为空、Space 过滤拒绝）。
2. Windows 别名/冒号/编码身份：`CON`/`con.txt`/`nul`/`COM1`/
   `lpt9.log`、尾点、`a/b`/`../alice`、冒号 ADS、百分号编码
   分隔照骑 actor/Space。现拒绝；模型 `llama3:8b`、
   `openai/gpt-4.1`、café/中文、空格 Space 名保留。
3. 影子字形：私用区/未分配/包围标记/行首组合标记照骑
   actor/model/version。现拒绝。
4. verdict 不可能计数：calls 超行数上限、单次 token 超存量
   上限仍对账通过。现按行数/token 上限拒绝。

验证：守卫 `tests/test_analytics_check_d_20261228.py` 先红 4
后绿 4（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9
净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：命名空间/别名/编码
actor/Space 今后清洗为空/过滤拒绝。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真 duckdb extra/账号。
