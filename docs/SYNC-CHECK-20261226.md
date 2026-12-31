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

## 续批 c（2026-12-27 残留面）
判定仍归 `sync_value`（新增 finite_clock/envelope_parts/
peer_rows/count_of/crdt_b64/json_shape/bundle_shape）。
1. **证明时钟 NaN 绕过期**：`now=nan` 比较恒假，过期证明照过；
   容器 now/method 裸崩。现有限时钟判定、方法/路径标签判定、
   哈希表只认 list/tuple 真 32 字节哈希。
2. **令牌/信封形状**：容器令牌 repr 哈希照收；非 dict 信封
   AttributeError 崩、信封 `v` 篡改照开、非 dict 明文照封。
   现令牌判定（同 state 口径）、信封形状+v 判定、明文只认 dict。
3. **bundle 形状白名单**：额外字段（含秘密）、容器
   node/created_at、垃圾 collect_errors 过验签；build_bundle
   垃圾照造包；crdt 非 base64 照收；payload repr 哈希。
   现字段白名单+标量判定、build 同判定、crdt 真 base64、
   JSON 形状判定不 repr 强转。
4. **状态面/回包形状**：垃圾 peers 行崩 status、容器 node_id
   骑行、裸串计数；对端回包非 dict/handshake 垃圾崩编排、
   sent_shas 裸串崩。现行/计数判定、回包 dict+有界读、
   handshake 判定、sent_shas 清洗。
5. 配套：ci16 已改证明 ts 接受十进制字符串（HTTP 头），
   sync-check b 守卫同轮更新口径。
验证：守卫 c 5 + a/b 9 = 14 passed，crdt+conflict 回归
18 passed（--noconftest 高载标注，CI 终局）。
残留：存量坏行不回写（删数据待 Hughes 批）；真对端双机
同步、CI 终态未验。

## 续批 d 2026-12-27（exact/secret/无界残留）
探针实证（只临时目录、假 secret）：evil str `strip()` 把标签读成
secret 形照收；scrub 良性键下 secret 值、`privateKey` 驼峰键、
`api_key_ref` 里 secret 值照骑行，共享 DAG 无界展开挂死；
冲突日志 NaN/inf 与 secret 形 from_node 照存；crdt_docs 垃圾/
secret 串照存；巨 int 时钟 OverflowError 崩；信封 secret 形 pub
照开；evil list 钩子造 peer 行、evil len 谎报计数；json_shape
NaN 读合法、深嵌套崩；实体额外 secret 字段过验签。
修复仍归唯一权威 `src/common/sync_value.py`：全 exact 类型、
secret 形标签拒绝、scrub 剥 secret 值+驼峰凭据键+`_ref` 只留
非 secret 引用+节点/深度预算、冲突只留有限数、crdt_docs 只留
b64 字母表、时钟巨 int 中性、json 只认 exact JSON+有限数+有界、
实体字段白名单。守卫 `tests/test_sync_check_d_20261227.py` 先红
后绿 5；窄回归同步全套 37 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。存量坏行读面清洗不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：
CI 终态、全量 conftest、常驻旧树、真双机同步、Windows 真机。

## crdt-check 20261227（协同残留面）

范围：pycrdt Doc 物化/对账/合并残留；sync a/b/c/d 已判定面未重做，探针只临时目录先实证全中。判定扩唯一权威 `src/common/sync_value.py`（`clean_crdt_fields`/`judged_client_id`）。

真缺陷与修复：
1. 远端 Doc 物化未判定：NaN/嵌套 Map 值崩 winner 哈希且毒 Doc 已先落账本、重复键后者胜、非 JSON 串成 payload、巨键/无界字段数照入。现严格 JSON+exact 有界判定，非法实体 kept 且不落账。
2. 删除标记任意值判删（"0" 也删）、本地 payload 同名字段被吞。现标记只认精确 "1"，其余值作 payload 字段保留（int 1 编码歧义 delete-wins，reconcile 时丢弃不传播删除）。
3. secret 字段进物化 payload 与账本。现 scrub 且合并时对账清除账本内凭证字段再落账；reconcile 写 Doc 前先 scrub。
4. 本地毒 Doc 对账在 try 外崩整包；适配器 collect/put/delete 遇毒账本永久崩。现合并 kept 不拖垮整包，适配器以 store 真相重建 Doc 自愈。
5. client_id 垃圾（bool/负/天文/串）崩、deleted="false" 真值写删除标记。现 exact 判定中性 ValueError。
6. append-only outcome/conflicts 垃圾崩报告。现 outcome 白名单、conflicts exact list 封顶。

验证：守卫先红 6 后绿 6；窄回归守卫+sync a/b/c/d+crdt+conflict-replay 43 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。
残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、真双机同步、Windows 真机。
