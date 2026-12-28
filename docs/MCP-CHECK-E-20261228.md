# MCP-CHECK-E 2026-12-28 (续批 e)

范围：MCP 残留命名空间/大小写影子/拆分 secret/发现缓存形状。首批形状、sweep2/3、b approval、c exact/secret/无界、d 影子 classify/拆分 secret/规范重复已判定不重做。探针只临时目录先实证。判定归唯一权威 `src/common/mcp_value.py`，命名空间委托 principal_names、Windows 茎委托 path_value，不另立副本。24 家嘲讽常开到变态真狠，本批还账点：MCP 身份换个拼写就是第二个、secret 换个键名就明文落盘。

## 真缺陷与修复
1. **命名空间/保留/Windows 第二身份**：`CON`/`con.txt`/`COM1`/`null`/`global_legacy`/尾点照作 server 名；`agent:alice`/`human/alice`/`agent.alice`/`alice:ads`/`alice%3aads`/`../alice` 照骑 space/visible-bot/approval 身份。现拒绝；`console`/`café`/裸 % 散文保留。
2. **大小写影子重复**：`Alpha`/`ALPHA` 两 server 并存（写面/读面）、visible_bots 双份、env/headers `PATH`/`path` 双份一枚静默胜。现写面拒绝/去重保首形、读面首条胜、mapping 拒绝。
3. **拆分 secret + 影子字形**：`s.k-`/`sk@-`/`sk_-`/`ghp/.`+token 照骑 args/description/result；PUA/未分配/行首组合标记照骑 description/reason。现拒绝/读空；café/中文保留。
4. **secret 值换键名明文落盘 + 回显泄漏**：`X-Custom: Bearer sk-...`/`FOO=sk-...` 不迁移 vault 原样进 servers.json；redact 只脱 env/headers，url secret query 与 `--api-key <secret>` arg 原样回显。现 secret 形值一律迁移 vault（存量同值 legacy 不卡撤销路径），url/args 回显脱敏。
5. **发现缓存工具名 + 重复 JSON 键**：secret/巨长/影子字形工具名照进聊天/授权面（此前只判 description），大小写影子工具双份；servers.json `"enabled":false,"enabled":true` 后写胜静默启用。现工具名判定/去重保首形，重复键读面拒绝（配置人话错误、发现缓存读空）。
6. **授权归一不一致**：写面存判定后身份（全角->规范），`server_visible_to` 却 exact 比较，全角员工/空间永远匹配不上；命名空间存量绑定照授权。现授权面同走 identity 判定归一，大小写仍 exact（`ALICE` 不是 `alice`），垃圾绑定授权无人。

## 验证
守卫 `tests/test_mcp_check_e_guards.py` 先红 6 后绿 6。窄回归 mcp b/c/d/e 守卫 20 passed；sweep2/claim-cas/idempotent 31 passed（`--noconftest` 高载标注，终态以 CI 为准）；mcp_presets 4 红为环境缺 fastmcp 基线（stdio validate 导入 adapter），非本批。ruff F,E9 净。premerge 脚本不在树内未跑如实。tests 零删除。

残留：存量坏行读面清洗/丢弃不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：命名空间/别名/编码 MCP 身份与大小写影子重复今后拒绝，secret 形 env/header 值今后迁移 vault，重复键配置今后拒绝读取。未验：CI 终态、全量 conftest、常驻旧树、真外部 MCP、Windows 真机、真账号。
