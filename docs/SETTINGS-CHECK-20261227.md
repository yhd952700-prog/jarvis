# SETTINGS-CHECK 20261227 设置核查

范围：设置残留面——聊天工具开关（chat_tool_settings）、系统设置
聚合（system_settings）、语音调参适配（voice/settings）+
双引擎 voice 契约。账号策略开关（lock-check-c 已判定）、日志
保留（retention 判定已在）、模型配置（config-check-b）未重做。
探针先实证后修，形状判定新唯一权威
`src/common/settings_value.py`（旗标委托 restart_value、文本
委托 open_value、params 清洗委托 log_value.judged_jsonable）；
语音调参语义仍归 TS 核心，Python 只判 verdict 形状。

## 真缺陷与修复

1. **开关假值读真**：`set_chat_tool_enabled(tid, "false")`
   经 `bool()` 落盘 true、工具被启用。现只认真 bool，垃圾
   ValueError 零写入；容器 tool_id repr（含 secret）进拒绝
   文案，现判定 token 不回吐；容器 path 裸 TypeError，现判定。
2. **存量覆盖键永生**：未知工具键与 10 万字键每次写入原样
   重写。现只留登记工具的真 bool 覆盖，坏键丢弃不回写源文件
   以外的数据。
3. **聚合回吐/崩**：system settings 单项失败 `error` 原样回吐
   异常文案（含 secret），容器模型 id/provider `str()` repr
   上屏，非 dict 行崩整段，`key_present="false"` 读已配置，
   容器 principal/is_root 裸串 subtree 假根。现全判定，错误
   只留类型名，坏行跳过。
4. **voice verdict 篡改**：`ok="false"` 读通过、垃圾 verdict
   KeyError、stored 源缺值泄漏 sentinel 对象、
   `env_override="false"` 读真、保存拒绝文案回吐容器原值。
   现 verdict 形状判定 fail-closed，stored 数值形状判定
   （float/bool quirks 既有语义保留），文案不回吐。
5. **双引擎契约崩/骑行**：容器 space str() 化、容器 method
   unhashable 崩、非映射 response/error 崩、容器 error
   name/message repr 进抛错、transport/sidecar 异常原文回吐、
   非映射 sidecar outcome KeyError。现全判定，错误只留类型名，
   params 经 judged_jsonable 清洗（secret 键丢弃）。

## 验证

守卫先红 5 后绿 5 passed；回归 dual-voice + log-retention +
download-tool-guards + 本守卫 21 passed（`--noconftest` 高载
标注，终态以 CI 为准；system-settings 两例为 --noconftest
fixture 环境 error）；ruff F,E9 净。

残留：存量坏行只跳过/清洗不回写（Hughes 已批删坏行，须
备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真 sidecar 语音环。

## 续批 b（2026-12-27）

范围：双引擎 reminder-settings 契约（envelope/build/unwrap/
client/sidecar/judge）、account_settings 存量键、log
RetentionUpdate 强转。首批开关/聚合/voice、lock 账号策略、
retention 判定未重做。判定扩唯一权威 `settings_value`
（judged_reminder_space/method/params、reminder_error_parts
委托 failure_value、judged_account_settings 委托 lock_value）。

真缺陷与修复：容器 space repr（含 secret）进信封/十万字照收，
现垃圾读 global_legacy；unhashable method 崩、未知 method
回吐、裸串 params 崩、secret params 骑行，现全判定
fail-closed；非映射 response 崩、容器 error name/message
repr 回吐、refusal params secret 骑行，现判定中性；
transport/sidecar 异常原文回吐、非映射 outcome 崩、垃圾
信封触达 sidecar，现只留类型名、垃圾零触达；account 未知/
天文存量键每次保存原样重写，现读面只留已知键判定值（源文件
读不回写）；log retention int 强转 bool/str，现 StrictInt。

验证：守卫先红后绿 4 passed（`--noconftest` 高载标注，终态
以 CI 为准）；dual reminder-settings/reminder-check 回归在
稀疏树因缺 src.kernels 等模块红，为既有环境面；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+清单
+CI 绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar、Windows 真机、真账号。

## 续批 c（2026-12-27）

范围：chat 分档拷贝/开关文件读写、voice 保存/载入、account
载入残留面。判定扩唯一权威 settings_value
（judged_settings_document 委托 config_value 有界无重复键、
judged_grade、judged_voice_save）。

真缺陷与修复：grade_for 浅拷贝 permissions 可毒化登记表
（含未知档），现判定拷贝；开关文件无界整读、重复键
last-wins 静默改开关、深嵌套崩，现 stat 有界+判定解析
垃圾读空；_write_overrides 直写垃圾/secret 键，现只写
登记工具真 bool；voice 篡改 ok verdict 后垃圾值（含
secret 容器）照落盘，现保存前形状判定零落盘，载入深
嵌套 RecursionError 崩、重复键 last-wins，现判定解析；
account 无界整读+重复键，现 stat 有界+判定解析，日志
只留异常类型名。

验证：守卫先红 5 后绿 5 passed，b+c 回归 9 passed
（--noconftest 高载标注）；首批守卫稀疏树缺
src.gateway.account_context 既有环境红；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar、Windows 真机、真账号。

## 续批 d（2026-12-27）

范围：日志保留设置/报告、系统聚合 key_status/usage、聊天
有效开关、语音 fact/env、settings_value evil 钩子残留面。
判定扩唯一权威 settings_value（judged_retention_settings/
report、judged_key_status、judged_voice_fact、exact 文本）。

真缺陷与修复：保留文件无界整读、重复键 last-wins（999 胜）、
未知 api_key/junk 保存原样重写，现 stat 有界+判定文档+只留
已知键；清理报告 api_key/五千字名原样回吐前端，现白名单
判定有界，报告 tmp 可预测名跟随符号链接覆写目录外文件，
现 atomic 唯一权威；env 垃圾值读 override 真但实际回落，
现只有可解析整数算生效覆盖；effective 篡改
default_enabled="false" bool() 读 True 与 is_enabled 不一致、
web enabled()="false" 读 True，现只认真 True；语音 _fact
巨 int str() 崩、env 原值无界进 IPC，现判定 fact+env 有界；
系统聚合 key_status 原样骑行 secret/容器、usage 原样、
裸串 subtree 逐字拆 owners、模型无界，现全判定封顶；
judged_path/overrides/grade evil 子类钩子崩且 secret 外抛，
现 exact 类型/unbound 访问钩子不跑；log_usage/prune 容器
目录裸崩，现 judged_log_path 中性拒绝。

验证：守卫先红后绿 6 passed；回归 settings a/b/c+
retention+log+retention-defaults 28 passed、dual voice
4 passed（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。

## 续批 e（2026-12-27）

范围：小 JSON 设置文件残留面——authority_mode、privacy
（web_research）、workspace 名字（brand）、wake 监听、
host-command confirm。首批/b/c/d 开关/聚合/voice/reminder/
account/log/retention 已判定面未重做。判定扩唯一权威
settings_value（judged_workspace/privacy/wake/authority
settings，文档判定委托 judged_settings_document）。

真缺陷与修复：五文件无界整读、重复键 last-wins 翻开关——
authority standard→full、联网检索关→开、常驻监听关→开、
危险命令确认开→关、工作台名字被后键影，现 stat 有界
1MiB+判定文档重复键拒绝，失败方向各自 fail-safe；未知/
secret 键每次保存原样重写，现只留已知判定键；brand 容器
名字以 repr（含 secret）冒充品牌、十万字名字照显，现名字
槽 exact 有界（zh40/en80 与改名写上限一致）垃圾回默认；
wake 保存直写跟随符号链接覆写目标文件，现 atomic 唯一
权威判定重写。

验证：守卫先红 5 后绿 5 passed；窄回归 settings b/c/d+
authority+voice-b+confirm 36 passed/5 红为 --noconftest 缺
AUDIT_DB_PATH 既有环境（设临时路径 authority 10 passed），
web_research+dual brand 37 passed（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、真 sidecar、Windows 真机、真账号/真麦克风。

## 续批 f（2026-12-27）

范围：`settings_value` 唯一权威本体残留 exact/secret/无界
形状。a–e 开关/聚合/voice/reminder/account/log/retention/
小 JSON 设置文件已判定面未重做。探针只临时目录先实证。

真缺陷与修复：exact secret 形文本照骑行——工作台名字、
authority updated_by、privacy/retention 时间戳、key_status
name/model、清理报告 notice/行名、tool id、grade 字段原样
上屏/进拒绝面，bidi/surrogate 文本同骑，现 `_exact_text`
拒 secret 形（委托 session_value）与 Cc/Cf/Cs/Zl/Zp；
judged_path secret/bidi/surrogate 路径照收，现拒绝；
account evil dict `get` 钩子崩并外抛 secret、voice verdict
evil dict `get` 造 ok 通过、evil-eq field/source 冒充、
evil int 比较钩子崩 voice save，现全存储读 exact 类型；
judged_overrides known evil iterable 钩子崩、巨存量 dict
整表走，现 known 只认 exact 容器有界 10000、按登记表查；
grade permissions / allowed_models / 报告行无界整表扫描
后才截断，现扫描封顶 1000。

验证：守卫先红 4 后绿 5 passed；窄回归 settings a–f
30 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、真 sidecar、Windows 真机、真账号。

## 续批 g（影子/隐形/一致性形状）

范围：settings a–f 已判定面未重做，探针只临时目录先实证。
判定仍归唯一权威 `src/common/settings_value.py`（影子折叠
委托 `principal_names.shadow_fold_text`，路径段委托
`path_value.alias_component_or_none`）。

真缺陷与修复：存量影子键被忽略——ZWSP 拼写的显式
`false`（自助注册/联网检索）落回默认开、authority mode
影子读默认、wake 开关影子丢失，现已知键 exact/影子拼写
同判、冲突重复更安全的 false 胜、evil str 子类键不跑
eq 钩子；tool id NFD/全角是第二身份、存量影子禁用
override 匹配不上登记表（工具照开），现 identity NFKC
规范化、影子存量行匹配、冲突禁用胜，grade permissions /
allowed_models 影子重复双行现规范去重；非字符与纯标点/
纯组合标记文本照骑工作台名等读面，现拒绝，合法名
NFC+Zs 折叠一身份；假/未来/0001 时间戳照呈现，现真实
过去 ISO 才呈现并规范化；负 spend/age 照骑、-0.0 非
规范，现拒绝/归一；清理报告 after>before 编造，现钳制；
ADS/保留名/尾点路径照收，现段判定拒绝；voice verdict
影子 field/source 读垃圾，现规范词读真值。

验证：守卫先红 6 后绿 6 passed；窄回归 settings a–g
36 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、真 sidecar、Windows 真机、真账号。
