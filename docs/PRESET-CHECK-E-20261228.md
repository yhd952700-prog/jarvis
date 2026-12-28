# PRESET-CHECK-E 2026-12-28

预设残留新形状核查。preset 首批/b/c/d 与 catalog-h preset 影子键（仅大小写）已判定面未重做；探针只临时目录先实证全中。判定归唯一权威 `src/common/preset_value.py` + `catalog_value.shadow_known_key/squashed_key`（影子折叠委托 principal 权威、保留参数委托 oauth 权威、严格 JSON 委托 atomic 权威），不另立副本；preset_value 本地弱保留参数副本删除。24 家嘲讽常开到变态真狠。

## 真缺陷与修复
1. **影子已知键全脸**：全角/分隔符/camel 拼写（`ｉｄ`、`base-url`、`baseUrl`、`api-key`、`apiKey`）在 preset_row / MCP 目录 / custom 注册 / 表 facts 四面照骑或静默丢弃，绕过 TS 核心 exact `api_key` 拒绝。现 squashed 影子判定拒绝；exact `api_key` 在 custom/facts 面仍跨 IPC 供 TS 拒绝，row/MCP 面 exact 亦拒绝；普通未知键保留。行/条目键数与键长有界、非 exact str 键拒绝。
2. **保留授权参数影子拼写**：`code-challenge`/`codeChallenge`/`redirect-uri` 照骑 extra 参数。现委托 oauth 权威 squashed 判定，本地弱副本删除；影子重复键一并拒绝。
3. **合法 URL extra 值误杀**：内置 chatgpt `resource=https://api.openai.com/v1` 被标签形状（`//` 空段）拒绝，oauth 模块导入即崩（基线同红，preset guards 收集错）。现值判 exact 有界文本 + secret/拆分 secret 拒绝，URL 保留。
4. **status facts evil/无界**：evil dict/list/set 钩子造假 match/enabled/credential/tools；20 万 discovered tools 烧约 24 秒、servers facts 无界。现 exact 容器、扫描 10000 收集判定上限 512、影子服务器名折叠同名、凭证成员 exact 迭代判定。
5. **legacy overlay 迁移**：重复键后写胜改 preset id、NaN 照骑、文件/行数无界整读整插。现 1MB 有界读 + atomic 严格 JSON + 行数封顶 512。

## 验证
守卫 `tests/test_preset_check_e_20261228.py` 先红 5 后绿 5；窄回归 preset 首批 guards+b/c/d/e 26 passed（guards 基线收集错本批修好）、catalog g/h+e 15 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：影子已知键/api_key 拼写预设行今后拒绝，legacy overlay 超 1MB/512 行截断封顶。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
