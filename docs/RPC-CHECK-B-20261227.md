# RPC-CHECK-B 2026-12-27 远程核查续批 b

范围：MCP 远程调用残留 exact/secret/无界/影子/一致性形状；
rpc 首批（call/session fingerprint/result/discover）、
bridge-check-c（rpc 结果 secret/evil/发现缓存/快照）已判定面
未重做，探针只临时目录先实证全中。判定仍归唯一权威
`src/common/rpc_value.py`（unsafe 文本委托 `mcp_value`
新公开 `mcp_unsafe_text`，emoji 变体选择符保留合法用途）。

## 真缺陷与修复

1. **聚合无界**：节点预算不管总文本，参数/结构化结果/schema
   各 100×60k 字符串骑行 6MB/6MB/3MB。现总文本预算 262144
   （对齐 mcp 写调用参数字节上限），指纹每字段 1M。
2. **影子/隐形键值**：NFD/NFC、NBSP/空格 canonical 重复键
   双存，ZWSP/非字符键、代理/非字符值照过参数；指纹 env
   代理字符崩 UnicodeEncodeError。现 canonical 重复键拒绝、
   unsafe 键值拒绝（正文多行/变体选择符保留）。
3. **结果隐形/evil**：bidi/非字符/ZWSP 正文照骑模型，
   evil result/item 属性钩子崩判定。现 unsafe 正文条目丢弃、
   属性安全读取（钩子异常读缺席）。
4. **发现双 schema/垃圾注解**：benign `input_schema` 遮
   locator `inputSchema` 判 read，annotations 非 dict 丢
   destructiveHint 判 read，schema 非 dict 换空 schema 判
   read。现双拼写须一致、垃圾 annotations/schema 整工具
   拒绝（None 仍合法缺省）。
5. **保留身份**：`principal:`/`role:`/`global_legacy`/
   `__unassigned__`（含全角）照作 agent/Space 身份。现
   squashed 保留判定拒绝（human/feature 同形）。

## 验证

守卫 `tests/test_rpc_check_b_guards.py` 先红 5 后绿 5；
窄回归 rpc 首批+b 11 passed，bridge-c+mcp b/c/d+sweep2/3
50 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。部署注意：单次参数/
结构化结果/schema 总文本 >262144 字符今后拒绝/读空；
双 schema 拼写不一致的外部工具今后不登记。
如实未验：CI 终态、全量 conftest、常驻旧树、真 MCP
server/账号、Windows 真机。
