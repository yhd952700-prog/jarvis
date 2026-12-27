# SYNC-CHECK 2026-12-26

判定收归新唯一权威 `src/common/sync_value.py`（文本判定委托
`validator_value`）；pairing-check 已覆盖对端登记/令牌包装，
未重做。探针先实证。

## 真缺陷与修复
1. **存量 enabled 假值开同步**：状态文件 `enabled="false"`
   在对端面/编排层真值读开。现 load 清洗只有真 True 开，
   网关与编排显式 `is True`。
2. **状态形状垃圾崩面**：peers 裸串、pairing 哈希裸串、
   tombstones/crdt_docs 列表使状态面与墓碑/Doc 账本崩。
   现 load 清洗（坏行丢弃、有效墓碑保留），record_tombstone
   形状判定，crdt 保存只收文本 Doc。
3. **bundle 实体形状照收**：容器 kind/id repr 身份、list
   payload、`deleted="false"` 真值删、数字 crdt 全过验签。
   现 entity_shape_ok 判定 + 实体数封顶，make_entity 同判定
   （垃圾 ValueError 不造包）。
4. **非 dict bundle 崩**：apply_remote_bundle list 入参
   AttributeError。现 ValueError 拒绝。
5. **冲突日志垃圾/泄密**：非 dict 行崩去重、limit 垃圾崩、
   任意字段（token/approval_id）原样落日志。现白名单标量
   清洗、垃圾行跳过、limit 判定。

## 残留
存量坏行读面清洗不回写（删数据待 Hughes 批）；bundle
payload 内部字段形状归各 store 适配器，未在本批重做。

## 续批（残留面）
判定仍归 `sync_value`（新增 scrub_credentials/payload_or_none/
clean_turns，adapters 旧剥离表删除委托唯一权威）。
1. put payload 列表/裸串崩、容器 id 照写。现形状判定拒绝，
   payload 全类剥凭证+approval_id（bots/groups/settings
   collect 同口径，旧只 tasks 剥）。
2. merge_append_only turns 裸串逐字崩、垃圾 turn 崩、
   bool/float turn 截断冒充、容器 role/content repr 落聊天。
   现 clean_turns 只认真 int+文本，本地存量同清洗。
3. knowledge text 容器 repr 入库。现非文本拒绝，source/title
   标签判定。
4. verify_proof ts float/字符串照验、nonce 容器 str() 拼。
   现 ts 只认真 int，nonce/pub/proof 只认有界文本。
验证：守卫 b 4 + 原 sync 5 = 9 passed（--noconftest 高载
标注，CI 终局）。
