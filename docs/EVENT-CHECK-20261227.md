# EVENT-CHECK 20261227

范围：事件残留面——内核 EventBus/Event/Subscription、
signal_envelope 跨进程信封、网关 events 归属/摘要面。
dual-engine event-json-safe/signal-coalesce（TS 判定核心）、
heartbeat stream 判定、queue/push/notify 已覆盖面未重做，
探针先实证。

新唯一权威 `src/common/event_value.py`，kernels/event、
signal_envelope、gateway/events 委托，不建第二权威。

真缺陷与修复：
1. history limit 0/负数返回全量、垃圾崩；max_history 垃圾
   崩/10^12 无界。现 limit 只认真 int 钳 [0,100000] 垃圾读
   0，max_history 垃圾读默认 10000 钳上限；垃圾
   correlation/type/since 过滤读空不崩不全量。
2. 容器归属 str() repr 骑行 space 身份（含 secret）、容器
   type 崩 is_approval、裸串 metadata/tags 崩、垃圾 scope
   读最宽。现 Event 构造+publish 复判清洗，垃圾 scope 读
   L7 最严，归属只认真文本/int。
3. `approval_authority="false"` 真值放行审批事件、
   `active="false"` 照投递、垃圾 scope 崩 matches、垃圾
   space 绑定清洗成 None 会扩宽系统面。现旗标只认真
   True，垃圾绑定/过滤停用订阅，订阅 scope 垃圾读 L0。
4. publish 非 Event/容器 type 半路崩留 seq/history 部分
   状态；subscribe 非 callable/容器 type 假成功或崩。现
   入口判定中性 ValueError，状态不动。
5. cursor 收 `+5`/Unicode 数字；pin 容器 key repr 且槽
   无界；retry 浮点下标崩、bool 冒充。现 cursor 只认
   ASCII 数字，pin 判定+1024 槽封顶，retry 只认真 int。
6. 信封 priority 容器崩 TypeError、correlation 容器骑行、
   NaN/Infinity 载荷照收、source/topic 无界。现
   SignalRejected fail-closed，载荷 allow_nan=False。
7. 网关空主体归属全真（无 principal 事件全可见）、容器
   sub/scope/priority/correlation 以 repr 上屏、sovereign
   真值字符串放行。现归属只认真标签，摘要清洗，
   sovereign 只认真 True。

验证：守卫 tests/test_event_check_20261227.py 先红 7 后绿
7；回归 kernels/event + gateway events surface + tier1-e
notify 43 passed，rakazo signal envelope 4 passed
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、真 SSE 长连、
Windows 真机。

## 续批 b（同日）

范围：事件残留面续——订阅归一/假成功、总线篡改状态、
死信旗标、信封归属冒充。首批已覆盖面未重做，探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/event_value.py`）：
1. `subscribe(" task.done ")` 存原始键、发布按归一类型查，
   静默永不投递。现类型归一后存键。
2. 垃圾 space/company/correlation/filters 订阅返回 id 却
   永不投递（假成功行）。现不存行、不扩宽、不崩（保首批
   契约）。
3. 篡改总线状态崩/留部分状态：`_seq`/`_max_history`/
   `_max_dead_letters` 垃圾崩 publish 且历史已入；订阅表/
   历史/相关索引/死信/pin/lock 垃圾崩各面；垃圾条目崩
   history/replay/chain/stats，相关链裸串逐字拆。现入口
   `_repair_state` 全判定清洗，垃圾条目丢弃，计数器有界，
   stats 容器不骑行。
4. `get_dead_letters(unresolved_only="false")` 扩宽到已
   解决行。现只有显式 False 扩宽。
5. 子进程信封 payload 声称 agent/company/task（及无宿主
   space）被抬升为事件归属冒充。现归属只认宿主，声称键
   构造前摘除；垃圾 bus 读 SignalRejected。

验证：守卫 tests/test_event_check_b_20261227.py 先红 5 后
绿 5；回归首批+rakazo 信封+signal 22 passed
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留/未验同首批。

## 续批 c（同日）

范围：双引擎 event-json-safe 适配残留面 envelope/build/
unwrap/client/sidecar/judge；首批/b 内核信封网关、TS 判定
核心未重做，探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/event_value.py`，
委托 `failure_value` 不另立副本）：
1. 容器 space repr（含 secret）进 IPC 信封、十万字照收。
   现只认有界单 token，垃圾读 `global_legacy`，垃圾 build
   Space 仍 MissingSpaceError。
2. unhashable method 崩、未知 method 原样回吐、裸串 params
   崩、secret 键 params 原样进请求。现全判定 fail-closed
   中性报错，secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error name/message
   repr 回吐、拒绝 params secret 骑行。现中性判定，真 TS
   拒绝仍 typed 带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封
   触达 sidecar、非映射 outcome 崩。现只留类型名，垃圾零
   触达 sidecar，malformed fail-closed。

验证：守卫 tests/test_event_check_c_20261227.py 先红 5 后
绿 5；回归首批+b+dual event-json-safe 22 passed / 1 红为
稀疏树 AUDIT_DB_PATH 既有环境（stash 对照同红，
--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写不删。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar 判定、Windows 真机、真 SSE。

## 续批 d（同日）

范围：网关事件投影残留面——摘要文本、载荷投影、SSE 帧名、
信号 kind；首批/b/c 已判定面未重做，探针只临时目录先实证。

真缺陷与修复（判定扩唯一权威 `src/common/event_value.py`，
脱敏委托 audit `projection_redact`/`redact_text`，表示判定
仍 TS 核心）：
1. 摘要 parts/text 原样骑行 secret 且无界（十万字照上屏）。
   现摘要经有界脱敏投影，封顶 512，outcome 只认判定标签。
2. 载荷投影逐节点遍历深嵌套/循环/十万条/evil 子类/bytes/
   set：挂死、崩、repr 骑行。现 `bounded_event_payload`
   exact 形状深度/条目/节点/文本封顶，垃圾读占位不 repr，
   NaN/Infinity/天文数不进 JSON。
3. 篡改 type 带换行可伪造 SSE 帧、容器 type 崩 backpressure
   判断、seq 天文照上屏、space 过滤 evil eq。现帧名/cursor
   判定、旗标 exact、seq 封顶、归属判定比较。
4. signal kind 十万字/控制符照回。现有界判定，垃圾读
   `events`，真映射不变。

验证：守卫 tests/test_event_check_d_20261227.py 先红 4 后
绿 4；回归首批+b+c+d+signal-coalesce 26 passed / 1 红为
稀疏树 AUDIT_DB_PATH 既有环境（设临时路径该例单独过，
--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写不删。未验：CI 终态、全量 conftest、
常驻旧树、真 SSE 长连、Windows 真机、真账号。

## 续批 e（2026-12-28）
影子/隐形残留：全角/NBSP 事件标签第二身份、bidi/零宽填充、纯标点、
拆分 secret、同形/保留归属照骑；影子 scope L0 读 L7、HIGH 读 normal；
影子 frame/pin/cursor 流名不一致；evil str/enum 钩子崩；metadata 影子
敏感键与规范重复键骑行。判定仍归唯一权威 `src/common/event_value.py`，
身份委托 `usage_label_or_none`，通配 `*` 规范一拼写保留，café/★/点分
类型保留。守卫 `tests/test_event_check_e_20261228.py` 红 5 后绿 5；
event a–e 回归 26 passed（--noconftest 标注，AUDIT_DB_PATH 临时目录）。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：全角事件身份今后规范为一身份，同形/填充/保留/拆分 secret
拒绝，影子 scope/priority 读真值。

## 续批 f（2026-12-28）
残留形状：evil int 子类比较钩子崩 history/counter/dead-letter
判定；evil datetime 子类 astimezone 崩、9999 年时间戳骑行；
evil Enum value 钩子崩 scope；归属命名空间/Windows 别名/斜杠/
ADS/编码拼写第二身份（agent:alice 与 alice 并存）；metadata
敏感同义词（pwd/cvv/signature/signing_key）与分隔变体
（api.key/a_p_i_key）照骑、大小写重复键并存、嵌套容器 secret
键原样骑行；payload 敏感/控制符键与 -0.0 骑行；摘要拆分
secret（s.k-…）未掩。判定仍归唯一权威
`src/common/event_value.py`，归属身份委托
`principal_names.principal_or_none`（human:alice 归一 alice，
café/中文/task-123 保留），不另立副本。守卫
`tests/test_event_check_f_20261228.py` 红 5 后绿 5；event a–f
回归 31 passed（--noconftest 高载标注，AUDIT_DB_PATH 临时
目录，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏
树未跑如实。存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。部署注意：命名空间/别名归属身份今后拒绝，
metadata/payload 敏感同义词与嵌套 secret 键今后剥离，
evil 子类与 2100 后时间戳读无信号。

## 续批 i（2026-12-28）
残留形状：实体/legacy 实体/编码/注入分隔/边缘身份
（alice&ampbob/alice&copybob/alice;bob/%61lice/.alice）照作
type/source/归属/pin/帧名/信封 source 与 correlation，
与裸名并存；metadata/payload 只扫原始前帽，垃圾/敏感
前缀藏掉真键；敏感同义词（jwt/dsn/database_url/
connection_string/access_key/auth_code/verification_code/
one_time_code）与编号变体（apikey2/api_key_0）照骑；
编码/Unicode 连字符 secret 照骑 payload 与摘要；影子
重复键静默覆盖；超 JS 安全整数照骑 payload/信封；
filler 字形照骑 payload；编码词表（h&#105;gh/&#76;0）
读错词；游标前导零第二拼写。判定仍归唯一权威
`src/common/event_value.py`，形状/边缘委托 principal、
命名实体委托 grant、解码委托 protocol、secret 形状
委托 session，不另立副本；描述性 metadata 文本保留
标点。守卫 `tests/test_event_check_i_20261228.py` 红 6
后绿 6。存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。部署注意：实体/注入/边缘事件身份
今后拒绝，编号敏感键今后剥离，超安全整数读截断/
拒绝，编码 scope/priority 读真词，前导零游标拒绝。
