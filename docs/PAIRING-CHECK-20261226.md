# PAIRING-CHECK 2026-12-26

判定收归新唯一权威 `src/common/pairing_value.py`（通用文本/
主体判定委托 `token_value`）；relay-check 已覆盖 lan_relay
配对本体、token-check-b 已覆盖配对码 attempts/主体/同步
令牌哈希，未重做。探针先实证。

## 真缺陷与修复
1. **无过期配对码永久有效**：存量行 `expires_at` 缺失/垃圾
   时 `epoch_expired(None)` 读未过期，正确码永远能 claim。
   现 `code_alive` 形状门：过期时刻须真有限数、used_at
   任何真值（含 `"false"`）即烧毁；生成/claim 剪枝同口径。
2. **注册表存量垃圾行崩面/骑行**：非 dict 行、无 id 行、
   容器 device_id 使 find/list/revoke/revoked 名单崩；
   容器 name/principal、垃圾时间戳原样进列表。现读面过滤
   + `clean_public_device` 清洗，垃圾 revoked_at 仍读已
   撤销（fail-closed），bind 合并排序垃圾 created_at 读
   最晚不冒充最早。
3. **注册表损坏静默覆盖**：`gateway_devices.json` 损坏读空
   后下一次 mutate 整表覆盖，设备与证据全失；devices 形
   状垃圾连带丢有效配对码。现损坏先隔离
   `.corrupt-<ts>` 保留，形状清洗内存读面、有效码保留。
4. **登记/绑定形状**：list name 崩、list principal 照存、
   换行/bidi 名字落盘、relay id 路径形照收、hash 非文本
   崩。现 id/主体/名字判定，垃圾写面 ValueError；claim
   码只认数字、verify/登记 id 同 relay 头形状。
5. **relay 存量表垃圾**：tokens 裸串逐字拆成单字符令牌、
   容器 id/name repr 骑行、垃圾时间戳原样。现清洗，
   裸串 tokens 读空。
6. **sync 对端登记形状**：list name/base_url str() 化
   repr 落盘、token 带空白照包装、PeerIn 无界（十万字）、
   垃圾 peers 行崩 get/update/migrate、update_peer 可写
   明文 token 与任意字段、`set_enabled("false")` 真值开
   同步。现名字/地址/令牌判定、模型封顶、垃圾行跳过、
   update 只许进度字段、只有真 True 开同步。

## 残留
存量坏行读面清洗不回写（删数据待 Hughes 批）；配对码
猜错计入全部未过期码尝试（既有防枚举口径，未动）。

## 续批 b（2026-12-27）
首批面未重做；查 attempts 上限、claim/verify 模型、sync
旧明文令牌/状态保存、工具 device_sync、网关 sync 握手、
sync_status 存量行。探针先实证，守卫先红 7 后绿。

1. **attempts 耗尽码仍活**：`attempts>=5`/垃圾时正确码
   照 claim。现 `code_alive` 判定 attempts，达上限/垃圾
   即死。
2. **模型形状**：配对码 Unicode 数字（阿拉伯/上标/全角）
   照收，device_secret 带空白/控制符照收。现码只认 ASCII
   数字，secret 无空白控制符；claim 存量 code_hash 容器
   不再 str() 比较。
3. **旧明文对端令牌**：带空白/五千字 token 原样当凭据。
   现同登记口径判定，垃圾读空；包装解出非 UTF-8 人话
   ValueError。
4. **sync 状态保存**：非 dict/不可 JSON 形状照写或崩，
   owner 垃圾照存。现保存判定（dict/JSON/owner/enabled/
   peers/哈希清洗），load owner 同判定。
5. **工具 device_sync**：容器 action/name/token 经 str()
   成 repr 登记对端。现只认文字，容器拒绝，未知动作不
   回吐原文。
6. **网关 sync 握手**：篡改 created_at 崩剪枝、握手表
   无界。现篡改行剪掉、封顶 64、body pub/handshake_id
   只认文字。
7. **sync_status 存量行**：容器 name/base_url/owner 原样
   回吐。现标签/主体判定清洗；对端地址容器不再 str()。

残留：存量坏行读面清洗不回写（删数据待 Hughes 批）。
