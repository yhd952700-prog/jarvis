# OpenAPI 核查续批（2026-12-28）

范围：OpenAPI 残留新形状；openapi-check 20261227 与 schema a/b/c/d
已判定面未重做。判定仍归唯一权威 `src/common/schema_value.py`，
不另立副本。24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：
影子 operation 键静默丢弃、参数条目不判定、空合同读可用。

## 真缺陷与修复

1. **operationId 垃圾形状**：空格/边缘点/包裹/注入/斜杠/unicode/
   全角拼写照骑，生成 TS 名被静默改写成第二身份。现只认
   ASCII 字母数字加 `_.-`（首尾字母数字，双下划线与数字开头
   的真实形状保留）。
2. **影子/未知 operation 键**：`operationid` 旁 exact、
   `operation_id` 单独出现被静默丢弃；operation summary 拆分
   secret、`parameters` 垃圾、`deprecated: "false"`、tags 垃圾
   全未判定。现 operation 键白名单（x- 扩展保留），summary 全
   判定，deprecated exact bool，tags 判定文本，parameters/
   servers 委托同一判定。description 为多行散文且真实合同含
   「Key：/令牌：」中文散文会误触 secret 形扫描，故只判
   控制/bidi  dressing（换行/tab 除外），如实残留。
3. **路径影子分隔**：NBSP/表意空格、全角斜杠、双重编码穿越
   `%252e%252e`、编码模板括号 `%7Bid%7D` 照骑进生成客户端。
   现拒绝；café 路径与模板变量保留。
4. **参数条目不判定**：secret 形 name、重复 (name, in)（含影子
   拼写）、`in: body`、`required: "false"`、path 参数非必填、
   垃圾 schema、`$ref` 条目照骑。现 name/in/required/flags/
   description/schema 全判定（schema 委托 `json_schema_or_none`），
   重复身份拒绝。真实合同 4285 个参数 schema 全判定干净。
5. **servers/空合同/影子顶层/版本**：垃圾/secret/带凭据 server
   URL 照骑（localhost http 真实条目保留；metadata 主机仅声明
   不抓取，如实残留）；空 `paths: {}` 读可用零操作假合同，
   现拒绝；顶层影子 `Paths` 旁 exact 被无视，现拒绝；版本
   前导零 `3.01` 第二拼写拒绝。

## 验证

- 守卫 `tests/test_openapi_check_20261228.py` 基线红 4 → 绿 4；
  openapi 两批 9 passed。
- 窄回归 schema c/d + backend-suggest-a 14 passed
  （`--noconftest` 高载标注，终态以 CI 为准）。
- 真实 `openapi.yaml` 972 路径 / 1136 操作判定干净，
  `contract_status` available True，生成客户端计数 1136。
- ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

## 残留

存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：unicode/影子 operationId、
未知 operation/parameter 键、空 paths 合同今后拒绝；参数
schema 须判定干净。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 OpenAPI 账号。空 path-item 仍接受（verify
脚本漂移对照输入），如实残留。
