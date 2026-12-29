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

## 续批 d（2026-12-28）
首批/b 已判定不重做；查填充身份、远未来码、evil 容器、
peer 地址/名字/令牌、公开行第二判定、sync 影子名。探针
先实证，守卫先红 5 后绿。判定仍归 `pairing_value` 唯一
权威，地址委托 url_parse、弱令牌委托 token、连接状态
委托 device_value，不另立副本。

1. **填充身份绕 tombstone 复活**：存量 `relay_device_id`
   带空格时判定为有效行却永不匹配裸 id，register/bind
   在已撤销行旁新建活行。现注册表按判定后身份匹配
   （find/register/bind/revoke 同口径）；全角存量主体
   认回本人不误报 mismatch；claim 的 relay 头委托
   `device_id_or_none`（保留/Windows/纯标点头此前裸
   正则放行后 bind 未捕获抛错 500）；claim 主体用判定
   后拼写落盘，列表/撤销/绑定主体判定后比较。
2. **远未来配对码永久 + evil 崩 claim**：`expires_at`
   1e308/年 5138 照活，evil dict/`__bool__` 崩判定，
   attempts 4.9 截断放行。现过期封顶 7 天地平线
   （签发 TTL 300 秒）、exact dict、used_at 安全判定、
   attempts 只认整数形。
3. **peer 地址/名字/令牌垃圾照收**：`javascript:`/
   `file:`/无 scheme/影子字形/split-secret 地址，PUA/
   split-secret/行首组合标记名字，一字/弱词/重复令牌
   照登记。现地址只认 http/https 无 userinfo/fragment
   （url_parse 权威）、名字走展示判定、令牌至少 16 字
   且弱/占位判定（token 权威）；既有守卫弱令牌样本
   配套改强令牌。
4. **公开行第二判定**：connection_state 标签形判定让
   PUA 状态骑行，绑定 alice/ALICE/全角三份并存，
   行首组合标记名字骑行。现状态委托
   `device_value.connection_state_or_unknown`、绑定按
   影子折叠去重、展示文本拒行首组合标记。
5. **sync 对端影子名双份**：存量全角名与裸名并存，
   get/update 命中旧行。现 add/get/update 按判定后
   名字匹配，一对端一行。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮）；弱存量 peer 令牌读空须重新登记。

## 续批 f（2026-12-28，接管停线 e）

判定仍归唯一权威 `src/common/pairing_value.py`（principal
委托 actor identity-text、标注委托 mascot、peer_url 段委托
archive，不另立副本）。24 家嘲讽按 Hughes 令常开到变态
真狠，本批还账点：principal 第二身份照骑、peer_url 影子
段照骑、裸邮箱被拒。

1. **principal 第二身份照骑**：同义词/非 ASCII 命名空间
   （`account:alice`/`human`+CJK+`alice`）、leet 保留
   （`nu11`/`gl0bal_legacy`）、bank/pin 标注
   （`bank_account-<数字>`/`my pin is 1234`/
   `magic.link.<值>`）经通用 token subject 判定骑公开行
   与注册表写/比较面。现 `principal_or_none` 委托 actor
   identity-text 权威，注册表/cross_device/sync owner 面
   同走；全角折同一人、空格名/裸邮箱/read:docs 保留。
2. **peer_url 影子段照骑、普通段误拒**：`【alice】`/
   `human`+CJK+`alice`/`nu11`/`account:alice` 段照登记，
   `password-manager`/`token-count` 普通段被 split-secret
   误拒。现段判定委托 archive 命名空间/包裹权威，普通
   段中性化后判 split-secret；docs/guide、café、mary-ann、
   null、account-alice 保留。
3. **裸邮箱被拒**：`alice@example.com` 作 peer/device 名
   与 source 读 secret 形被拒，与 principal 保留定版矛盾。
   现确切裸邮箱保留，标注邮箱仍拒绝。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。部署注意：上述拼写
今后拒绝，裸邮箱名/source 保留。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真设备 relay/真账号。
