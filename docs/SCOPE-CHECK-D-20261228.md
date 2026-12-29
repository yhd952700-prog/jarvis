# SCOPE-CHECK-D 2026-12-28

范围核查续批 d。scope 首批/b/c 已判定面未重做，探针只临时
目录先实证全中。判定仍归唯一权威 `src/common/scope_value.py`
（填充字形委托 path、影子折叠委托 principal、解码委托
protocol，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复

1. **填充字形/变体选择符影子路由**：Hangul/Braille filler、
   对象替换字形、变体选择符照作闩路由与裸名并存第二身份。
   现委托 path filler 判定拒绝，变体选择符拒绝；café 与
   URL 路由保留。
2. **表意句点第二身份**：`127。0。0。1` 与 `127.0.0.1` 两把
   闩。现规范化折叠为同一身份。
3. **refusal 同形/编码拼写漏判**：Cyrillic 同形字、填充字形
   拆词、`\u006cacks` 转义拼写全漏判、每轮重问。现解码
   委托 protocol、影子折叠委托 principal；ZWSP 词间分隔
   （scope-b）保留读空格。
4. **refusal 否定误闩**：弯引号 `doesn’t`、`no longer in any
   way lacks…`、`lacks…, no longer true` 照闩 60 秒。现弯
   引号折叠、no-longer/not-anymore/no-more 时间否定短语在
   短语前后同判；`not authorized: lacks…` 真拒绝照闩。
5. **影子重复过期行藏新鲜闩**：过期首行占位、同键新鲜影子
   行被丢，闩读过期重问。现新鲜行胜过期行，皆新鲜首行胜。
6. **垃圾前缀扫描挂死+藏真行**：clean 先判路由（secret 扫描）
   后判过期，7 万条垃圾过期行扫描约 15 秒且真闩被 65536
   扫描帽藏掉。现先判廉价过期、扫描加宽至 262144。

## 验证

守卫 `tests/test_scope_check_d_20261228.py` 先红 6 后绿 6；
窄回归 scope 四批 + runtime_scope_core + tray-b 41 passed
（`--noconftest` 高载标注，AUDIT_DB_PATH 设临时路径；
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树
未跑如实；tests 零删除。

## 残留/部署注意

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：填充/变体选择符路由今后拒绝，
表意句点读普通句点，同形/编码 refusal 拼写今后闩，时间
否定句不再闩。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
