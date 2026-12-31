# GDRIVE-CHECK 2026-12-26

Google Drive 只读客户端核查。判定唯一权威
`src/common/gdrive_value.py`（通用 id 判定委托
`crm_value` 既有权威未重做）。守卫
`tests/test_gdrive_check_20261226.py`，离线 mock，
探针先实证、先红后修。

## 真缺陷与修复

1. **token 形状崩/注入**：数字/list token
   AttributeError 崩，含 CRLF/空格 token 照收进
   Authorization 头。现单行无空白判定，垃圾读
   未接通拒绝。
2. **写面形状照发/崩**：`page_size="x"` 崩、
   `True` 照发 1、list/dict query 照发参数、空/
   list file_id 拼路径（repr 身份）、`max_chars`
   负数切出怪文本且 chars 为负、`"x"`/`True` 崩/
   照切。现全判定零调用拒绝，page_size 整数仍
   钳 1..100，max_chars 钳上限 200 万。
3. **读面崩整表/repr 骑行**：应答非 dict、files
   非 list、坏行崩整表；id/name/mime/modified
   容器 str() repr 骑行，巨 size 照收。现坏行/
   无 id 行跳过、字段清洗、size 有界、非 JSON
   应答 list 读空、get 诚实报错。
4. **连接状态骑行/崩**：entry list 崩；scopes
   裸串子串命中 readonly 假真，visible_bots
   裸串、status/scopes 容器原样骑行。现 entry
   清洗，scopes/visible_bots 只认 list 逐项清洗
   去重，readonly 只认精确成员。

## 残留

- 存量坏行不回写（删数据待 Hughes 批）。
- 只读面不变：无写方法、scope 只申请
  drive.readonly；分页 nextPageToken 未接形状不变。
- CI 终态、全量 conftest、常驻旧树、Google
  Drive 真账号未验，终局证明仍是 CI。
