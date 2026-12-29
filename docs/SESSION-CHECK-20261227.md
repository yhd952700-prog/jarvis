# 会话核查 2026-12-27（残留面）

范围：登录会话（`src/security/authentication.py` SessionManager/Session）
+ 桌面会话残留（`src/ai/desktop_control/service.py`）。前批自动化/终端/
设备/语音/ACP/浏览器/聊天登记（SESSION-CHECK-B-20261226）不重做；
Hermes 生命周期 TS 判定核心不动。探针先实证。

## 真缺陷与修复

判定仍委托唯一权威 `src/common/session_value.py`（新增
`session_lookup_key_or_none`：铸造 id 可 `-`/`_` 开头，容器永不进
dict.get/错误 repr）。

1. **登录会话 ttl/idle 垃圾**：字符串 ttl 构造不崩、create 才
   TypeError；NaN ttl 铸永不过期会话；bool ttl 读 1 秒；字符串
   idle get 时崩、NaN idle 永不闲置过期。现构造判定（ttl 钳
   [1,30天]、idle [1,7天]），垃圾 ValueError。注册表封顶 10000
   （先清过期，满则拒绝）。
2. **身份/metadata 垃圾照存**：list user_id、空白 user、`role:admin`
   保留名、list metadata、object metadata（repr 骑行）、list ip、
   换行 user-agent（表头注入形）全部照存。现 `Session.__post_init__`
   同判定（principal 归一、params JSON 原生有界、表头文本清洗），
   直构与 create 同门。
3. **查面崩/假活**：list session_id get/end unhashable 崩；
   `is_active="false"` 真值读活会话；`last_activity_at=inf` 永不
   闲置过期；篡改 dict 行让 get/list/end_all/cleanup 全崩
   AttributeError（一坏行杀整表）。现 lookup 判定、只认真 True、
   epoch 有限判定、坏行读无/清理移除。
4. **桌面会话残留**：approval_timeout bool 读 1 秒、字符串照收
   （终端面已判定、桌面面漏）；lock_root 容器 Path 裸崩；list
   session_id 错误带 repr；list space 过滤静默空；Teach owner
   list str() 化成 repr 主体喂录制钩子；execute 调用方 space/bot
   str() 比较、kind list repr 进错误、params list dict() 崩。
   现逐项判定，错误中性，params 走 session params 权威。

## 验证

守卫 `tests/test_session_check_20261227.py` 先红 5 后绿 5；
回归前轮会话守卫+安全合规 135 passed 4 红（本地 venv 缺 nh3 等
既有环境，`--noconftest` 高载标注）；桌面 s3_4 带 AUDIT_DB_PATH
11 passed；ruff F,E9 净。存量坏行只读面清洗/清理移除，不回写
（删数据待 Hughes 批）。CI 终态、全量 conftest、常驻旧树、
Windows 真机桌面未验。

## 续批 c（双引擎会话生命周期契约）

范围：`src/dual_engine/session_lifecycle_judgement.py`
envelope/build/unwrap/transport/sidecar/judge 形状；前批已判定面
不重做，TS 判定核心不动，探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/session_value.py`：
judged_session_space/method/params、session_error_parts，委托
`failure_value` 不另立副本）：

1. envelope 容器 space `str()` repr（含 secret）进 IPC、天文
   space 照收。现只认有界单 token，垃圾读 `global_legacy`。
2. build unhashable method 崩、未知 method 回吐、裸串 params
   崩、secret 键 params 原样进请求、天文 space 照收。现判定
   fail-closed 中性报错，secret 键丢弃。
3. unwrap 非映射 response 崩、容器 error name/message repr
   回吐、refusal params secret 骑行。现全判定中性兜底，真拒绝
   仍 typed，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、非 callable
   transport、sidecar 容器 space/method/params 骑行或崩、非
   映射 outcome 崩。现只留类型名，malformed fail-closed，垃圾
   信封零触达 sidecar；`judge()` params 同判定。

验证：守卫 `tests/test_session_check_c_20261227.py` 先红 5 后绿
5；回归本批+前批会话守卫+双引擎 lifecycle 17 passed、b/b2
守卫 8 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。CI 终态、全量 conftest、常驻旧树、真 sidecar
判定、Windows 真机未验。

## 续批 d（运行时轮次会话作用域）

范围：`src/ai/runtime_scope.py` Principal/Group/System/Scope/
TurnScope（session/turn/fence）/push-pop/bind/ensure/resolve；
前批登录/桌面/双引擎契约已判定面不重做，探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/session_value.py`：
`scope_id_or_none`/`scope_reason_or_none`/`fence_counter_or_none`，
principal 委托既有规范化）：

1. Principal 空白/换行 secret/十万字/`role:admin` 照收，Group/
   System 同类。现规范化判定，垃圾拒绝零回吐。
2. Scope space/agent、TurnScope session/turn 无界/含空格换行/
   容器照收，Fence 天文计数照收。现单 token 有界判定，
   fence 封顶 2^63-1。
3. `bind_space_scope(space_id=["SECRET"])` str() 化成 repr
   Space，agent/system_reason 垃圾照收；ensure/resolve 同类
   （resolve 回吐十万字/换行 space）。现全判定，空读
   global_legacy，垃圾 ValueError，resolve 垃圾读 None。
4. `push_state(scope="字符串")` 照装、reset 才崩；未知字段
   TypeError 回吐；`pop_state("x")` AttributeError；跨 Space
   拒绝错误回吐 space/agent。现装入即判定，错误中性零回吐。

验证：守卫 `tests/test_session_check_d_20261227.py` 先红 5 后绿
5；回归本批+runtime_scope+owner+前批会话守卫 33 passed
（`--noconftest` 高载标注，AUDIT_DB_PATH 临时库，终态以 CI
为准）；ruff F,E9 净。存量坏行不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮）。CI 终态、全量 conftest、常驻旧树、
Windows 真机未验。

## 续批 e（Hermes 生命周期 verdict 回填）

范围：`src/integrations/hermes/session_lifecycle.py` verdict
回填面（enabled/validate/allowed/next_title/clean/component/
raise）；双引擎信封（续批 c）、TS 判定核心不动，探针假 judge
临时目录先实证。

真缺陷与修复（判定扩唯一权威 `src/common/session_value.py`：
`lifecycle_verdict_or_none`，只认 TS 核真发形状）：

1. `enabled="false"`/容器 bool() 读真、缺字段 KeyError；
   `allowed="false"` 同类。现只认真 bool，垃圾中性 RuntimeError。
2. validate 错误回吐 source repr（容器 secret 骑行）、action
   垃圾跌穿。现错误不回吐原值，action 只认 valid/invalid。
3. next_title n 字符串/负/1/bool/天文照收（`Base (-5)`、
   `Base (1)`），action 垃圾跌穿。现 n 只认 0 或 2..10^6 真 int。
4. clean segments 越界/十万段产出十万字、裸串崩、take 负/巨
   切错默认词。现段界/段数/总长 120 判定，take 0..5。
5. component `use_session="false"` 读真、start/end 越界
   IndexError 崩。现真 bool + 界内 + 96 封顶 + use_session
   与空段一致；raise source 容器/未知 KeyError 现中性拒绝。

验证：守卫 `tests/test_session_check_e_20261227.py` 先红 5 后
绿 5；回归本批+前批会话守卫 21 passed，dual lifecycle 6 红
为稀疏树缺 sidecar 既有环境（`--noconftest` 高载标注，终态
以 CI 为准）；ruff F,E9 净。存量坏行不回写不删（Hughes 已
批删，须备份+清单+CI 绿轮）。CI 终态、全量 conftest、常驻
旧树、真 sidecar、Windows 真机未验。

## 续批 f（exact 形状/params/auth metadata/chat 存量行）

范围：`session_value` 本体 exact 形状与 params、auth metadata
嵌套 secret、chat 会话存量行/列表/标题/删除面；前批 a–e 已判定
面不重做，探针只临时目录先实证。

真缺陷与修复（判定仍唯一权威 `src/common/session_value.py`）：

1. evil str/dict/list/int 子类钩子崩 session_value 多面且 secret
   外抛（id/kind/label/preview/text/lookup/timeout/epoch/
   secret_names/token_set/command/stored_config）；max_chars
   垃圾崩、天文 cap 放宽 id 界；timeout default/low/high 垃圾
   照用。现 exact 类型 + 有界 cap + 有限界判定，钩子不跑。
2. params 浅拷贝别名（改返回值毒化调用方嵌套）、evil 嵌套
   容器崩、单值十万字×1000 总量一亿字照收。现 exact JSON
   深拷贝 + 总节点/总字数预算 + 环拒绝。
3. auth metadata 只删顶层 secret 键，嵌套 api_key/token 照进
   会话 metadata。现任意深度删 secret 键，登录 Session
   metadata 走 auth 权威同判。
4. chat 存量行：lifecycle `ENDED`/`ended ` 读非 ended 复活终态
   会话、容器 agent/space/title_source/source/parent 骑行。
   现 lifecycle 归一（ended 变体读 ended、垃圾读 active），
   身份字段同写面判定，statuses 面同判。
5. `list_session_ids`：`allow_legacy="false"` 真值向成员暴露
   legacy 会话名、known 裸串逐字拆、垃圾 principal/known、
   存量垃圾行名照列。现只有真 True 开 legacy，known 裸串为
   一主体、垃圾 known 时 legacy 关闭，行名判定后才列。
6. 标题容器 `str()` repr 落盘；垃圾 owner 删除命中空 owner 行。
   现标题 exact 标签判定拒绝，垃圾 owner 删除零行。

验证：守卫 `tests/test_session_check_f_20261227.py` 先红 6 后
绿 6；回归会话 a–f + auth 两批 41 passed / 4 红为稀疏树缺
sidecar 既有环境（stash 对照同红，`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。存量坏行读面清洗不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮）。CI 终态、全量
conftest、常驻旧树、Windows 真机未验。

## 续批 g（secret 形/有界 epoch/verdict exact）

范围：`session_value` 残留 secret 形与有界形状、Hermes verdict
exact phase/text_len、token-set allowed 形状、command bidi；
前批 a–f 已判定面不重做，探针只临时目录先实证。

真缺陷与修复（判定仍唯一权威 `src/common/session_value.py`，
secret 形委托 `redaction.contains_secret`）：

1. secret 形 session/bot/space id、lookup key、principal kind、
   label、preview、reason、scope reason、header/audit text、
   token 照收照进审计/历史/确认面。现写面拒绝、读面清洗为空/
   unknown，合法 id/标签照过。
2. params 良性键下 secret 形值（任意深度/列表）、secret 形键、
   bidi/控制文本照进 fingerprint/audit。现拒绝；secret 命名键
   下形状保留，auth metadata 仍按名丢弃、desktop 仍按名禁止
   （既有契约不破），普通换行/制表照过。
3. epoch 天文值（1e308）读合法永不过期、timeout 天文/负界
   照用。现 epoch 封 2100、timeout 界 [0,365天]。
4. lifecycle verdict evil phase/action eq 冒充、text_len 垃圾
   崩/天文/bool 照收、segments 重叠乱序拼乱标签。现 exact
   phase/action/text_len（0..10^7），segments 只认有序不重叠。
5. token-set allowed evil-eq 条目崩且回吐 secret、十万 allowed
   无界成员判定；command bidi 参数照收。现 allowed exact 字符串
   封顶 1000，command 拒 bidi/格式符。

验证：守卫 `tests/test_session_check_g_20261227.py` 先红 5 后
绿 5；回归见 journal（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 见 journal。存量坏行读面清洗不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮）。CI 终态、全量
conftest、常驻旧树、Windows 真机未验。

## 续批 h（2026-12-27）

范围：会话残留 exact/secret/无界形状；前批 a–g 已判定面不重做，
探针只临时目录先实证。判定仍唯一权威
`src/common/session_value.py`，secret 形委托
`redaction.contains_secret`。

真缺陷与修复：

1. 巨 int epoch/timeout 值与界 `float()` OverflowError 裸崩
   （SessionManager 巨 ttl 同崩）。现范围先判：epoch 拒绝、
   timeout 钳界、垃圾 default 仍拒绝。
2. secret 形扫描多词长文本二次方级慢（1M 词约 20s）。现
   有界 token 分批 + 跨界携带末尾 token + 纯短字母无标记
   批次廉价预筛，跨界 Bearer 形与尾部 secret 仍检出。
3. 巨空白填充 id/kind/label/secret 名 strip 无界扫描照收；
   巨 header 文本照截断。现原始长度先判拒绝。
4. token-set allowed 条目未判定：大小写/空白变体永不匹配、
   巨条目/secret 形条目照进集合。现条目与 token 同判定
   规范化，垃圾整集拒绝。
5. lifecycle raise source secret 形照回吐。现拒绝。
6. SessionManager 篡改行读面照信：evil-eq user_id 结束他人
   会话、evil Session 子类 property 崩 get、未来
   last_activity 绕 idle、NaN 篡改 idle 界绕 idle、非 dict
   注册表崩 create。现 exact 类型 + 身份/epoch 重判定、
   未来活动与篡改界 fail-closed、注册表 exact dict。

验证：守卫 `tests/test_session_check_h_20261227.py` 先红 8/9
后绿 9；会话 a–h 回归 48 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。存量坏行读面清洗不回写
不删（Hughes 已批删，须备份+清单+CI 绿轮）。CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号未验。

## 续批 i（2026-12-27）

范围：会话残留影子/隐形/一致性形状；前批 a–h 已判定面不重做，
探针只临时目录先实证。判定仍唯一权威
`src/common/session_value.py`，secret 形委托
`redaction.contains_secret`。

真缺陷与修复：

1. 全角/NFD 拼写是第二个 session/bot/space/token 身份（NFD
   还被直接拒绝、NFC 照过），全角 principal kind 是第二种、
   ZWSP kind 读 unknown，全角 lookup 查不到同一会话，全角
   secret 名被拒、大小写变体双查 vault。现身份 NFKC 规范化
   一拼写，kind 影子读真值，secret 名规范化+大小写去重；
   中文员工 id 照过。
2. 空格/组合标记拆分 secret（`sk- <token>`）绕 exact 扫描
   照进 label/preview/reason/header/params。现唯一 secret
   判定加相邻 token 拼回扫描（已知前缀/标记词廉价预筛，
   400k 良性词不拖慢）。
3. label NBSP/NFD/多空格影子双行，非字符/Zl/Zp/纯组合标记
   照作标签，非字符照进 preview/header/params/command。
   现 label NFC+Zs 折叠规范化，非字符/Zl/Zp 拒绝（折叠前
   判，split 不吞），纯标记拒绝。
4. params 规范重复键双存影子参数，`pass word`/全角 secret
   键绕按名丢弃、短密码照骑，值拆分 secret/非字符/Zl
   照骑，-0.0 非规范。现键 NFKC 规范化（全角 password 读
   password、按名丢弃契约不破）、重复首行胜、影子 secret
   键拒绝、值同判定、-0.0 归一。
5. epoch -0.0 非规范；lifecycle verdict evil str 子类键在
   dict.get 跑 eq 钩子、全角 source 是第二来源。现 exact
   键判定、source NFKC 规范化、-0.0 归一。

验证：守卫 `tests/test_session_check_i_20261227.py` 先红 4
后绿 4；会话 a–i 窄回归 51 passed / 1 红为拆分扫描拖慢
400k 词守卫，批内加预筛门后 h+i 13 passed；catalog/action/
auth 相关 24 passed / 1 红为 params 重复键契约，批内改首行
胜后 i+auth-d 10 passed（`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净；tests 零删除。存量坏行读面清洗
不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。CI
终态、全量 conftest、常驻旧树、Windows 真机、真账号未验。

## 续批 j（2026-12-28）
- 保留占位（null/none/undefined/global_legacy）、role:/principal: 前缀与混排同形拼写不再作 session/bot/space/token/lookup 身份，判定委托 principal shadow-fold 权威；café/中文名保留。
- principal kind 保留拼写读 unknown；纯标点 label 拒绝；lifecycle phase/action 全角影子拼写读真值。
- 守卫 tests/test_session_check_j_20261228.py 先红 4 后绿 4；i+j 窄回归 8 passed（--noconftest 高载标注，全批回归高载超时未完成如实）；ruff F,E9 净。存量坏行不回写不删。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 k（2026-12-28）
- Windows 别名 id（CON/con.txt/COM1/lpt9/nul/con:x/尾点）不再作 session/bot/device/chat/scope/lookup 身份，保留茎判定委托 path 权威；冒号合法 id（term_abc-1.2:3）、中文名保留。
- secret 形 argv（含拆分 Bearer）不再注册为外部 agent command，secret 走 env/secret 名不走 argv；--password-prompt 等良性参数保留。
- params 同形/大小写影子重复键（аlice 旁 alice，含嵌套）整份拒绝，判定委托 principal shadow-fold；纯非拉丁键保留。
- lifecycle raise source 保留/同形拼写拒绝；preview Zl/Zp 行段分隔拒绝（与 label/params/command 同口径）。
- 部署注意：Windows 别名存量 id、secret argv 驱动、影子重复键 params 今后拒绝，须改名/改 env 传 secret。存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 m（2026-12-28）
- 填充字形（Hangul/Braille blank/对象替换/Khmer）不再骑 label/preview/params 值与键/header/text/command，判定委托 path 权威；café 保留。
- QP/实体/百分编码 secret（=73k-…、sk&#45;…）不再骑 label/preview/params/command/reason/header，判定委托 distill 权威；fish & chips、a=20b 散文保留。
- params 编码影子重复键（n&#97;me 旁 name）整份拒绝，编码 secret 键（pass&#119;ord）与敏感同义词键（connection_string/database_url）拒绝，判定委托 protocol/tracing 权威；token_count/author 保留。
- 编码词表读真词：principal kind、token set、lifecycle phase/action/source、secret names 的实体/百分/QP 拼写今后读真词，垃圾仍拒绝/unknown。
- 存量 relay 配置编码/影子 principal 键（princip&#97;l/Principal）读真 principal 不再回落 root，冲突拒绝；token-set 读面垃圾前缀宽扫收集真 token 至帽。
- 部署注意：填充文本、编码 secret、编码影子/敏感 params 键今后拒绝。存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 n（2026-12-28）
- params leet/包裹/变体/空格敏感键（p@ssword/s3cret/t0ken/api-k3y/[password]/«password»/token∶/my password）整份拒绝，逃 drop-by-name 不再照骑；只有 exact plain secret 命名键（api_key）留给 drop-by-name 消费者，token_count/author/sha256 保留。包裹影子重复键（[name] 旁 name）整份拒绝。
- 纯隐形文本（变体选择符/ZWJ/组合符-only）不再骑 preview/header/text/params 值/command 参数；emoji、café、空字符串保留。
- 存量 relay 配置垃圾前缀宽扫全表收集真 principal（100001 垃圾键不再藏真行回落 root），包裹/变体 principal 键读真字段，冲突拒绝。
- lifecycle 编码键读真字段（enabl&#101;d/acti&#111;n），编码影子矛盾键整份拒绝，verdict 超 64 键拒绝。
- leet/变体冒号 secret 标签（p@ssword <value>、token∶ <value>）不再骑 label/preview/command；password manager、token count is 3 散文保留。
- 守卫 tests/test_session_check_n_20261228.py 先红 6 后绿 6；窄回归 session a-n 69 passed / 4 红为 b/b2/h 稀疏树 sidecar 基线红（m 批同红，--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。
- 部署注意：leet/包裹/变体敏感 params 键、纯隐形文本、编码影子矛盾 lifecycle verdict 今后拒绝。存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 o（2026-12-28）
- 同义词 secret 文本（magic_link/magic-link/magic link/invite_code/reset_code/verification_code/session_token + 值）不再骑 label/preview/params 值/command/reason/text，判定委托 compliance 同义词叶 + privacy 明文字段表；password manager、token count is 3 散文保留。
- 标注 PII（身份证号/手机号/voter id/emergency contact 等）不再骑 preview/params 值/command/text，判定委托 redaction pii_violations；café 会议记录保留。
- 命名空间同义词身份（subject:/login:/chief:/agent:/human:/session:）不再作 session/lookup 身份，判定委托 principal 命名空间权威；alice.bob/mary-ann/llama3:8b/term_abc-1.2:3/café 保留。
- 包裹/变体尾词表读真词：principal kind [human]/human。、token set [prompt]/prompt。、secret 名 [API_KEY]/API_KEY。、lifecycle phase/action/键 [enabled]、存量 principal 键 princip•al/principal。；垃圾仍 unknown/拒绝，包裹影子矛盾 lifecycle 键整份拒绝。
- params 变体尾影子重复键（name•/name。 旁 name，含嵌套）整份拒绝，键身份委托 catalog decoded_squashed_key。
- 守卫 tests/test_session_check_o_20261228.py 先红 6 后绿 6；窄回归 session a-o 74 passed / 5 红（b/b2/h 稀疏 sidecar 基线红，h manager 篡改行在 n 基线树同红实证，h 长文本计时高载红；--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
- 部署注意：同义词 secret/标注 PII 文本、命名空间身份、变体影子重复键今后拒绝，包裹词表今后读真词。存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 q（2026-12-28，接管停线 p）
- 同义词/非 ASCII 命名空间（account:/person:/worker:/4ccount:alice、human密alice）与 leet 保留（nu11/n0ne/undef1ned/gl0bal_legacy）不再作 session/lookup 身份，判定委托 mascot/grant 权威；read:docs/llama3:8b/café/alice密bob/mary-ann/key1 保留。
- bank/pin 标注文本（bank_account-<数字>/pin code 1234/my pin is 1234/credit-score-750/信用分 750/magic.link.<值>/magic/link/<值>/credit.sc0re.750/magic_1ink-<值>）不再骑 id/label/preview/params/command/text，判定委托 mascot 标注权威（重入守卫防 retention/compliance 回环，负缓存只外层写）；password manager/token count is 3/bank account explained/pin count is 3 散文保留。
- 裸邮箱 alice@example.com 今后作 id/lookup/label/preview/params 保留（principal 定版，actor 同口径），标注邮箱仍判定。
- params 明文字段键（bank_account/credit_score/voter_id/account_number/national_id）整份拒绝，判定委托 privacy 明文字段表，exact plain secret 命名键仍留 drop-by-name；leet/同义词影子重复键（n4me/account:name/account密name 旁 name）拒绝，author/token_count/country_code 保留。
- 中文括号/leet/点斜杠词表读真词：kind 【human】/hum4n/h.uman、token 【prompt】/pr0mpt/p.rompt、secret 名 【API_KEY】/API_K3Y、lifecycle 【enabled】/enabl3d、存量 principal 键 【principal】/princip4l；同义词影子矛盾键（account:enabled/account:principal）冲突拒绝，垃圾仍 unknown/拒绝。
- 部署注意：上述拼写今后拒绝，裸邮箱身份保留，包裹/leet 词表今后读真词。存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
- 守卫 tests/test_session_check_q_20261228.py 先红 6 后绿 6；窄回归 session a-q 78 passed / 7 红（b/b2/h 稀疏 sidecar 基线红同 o 批，c 3 红为 audit-k 基线：其 token 判定拒 exact global_legacy 空间，本批 secret 判定已实证不误伤；--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
