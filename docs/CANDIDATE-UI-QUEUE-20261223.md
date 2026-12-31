# Candidate UI Queue — 2026-12-23

候选能力后端薄切片已合并，网关 / Adapter / UI 入口按本表排队。
单一界面负责人串行落地，不新增一级入口，菜单不变
（工作 / 组织架构 / 连接模型 / 设置）。

## 候选对账

候选 104 项全部入列，余 0：

- 首批 22（经营 6 / 创作 5 / 音乐 5 / 技术 6）：真集成 10 项，
  存量权威保留不重造。
- 次批 22（办公 6 / 数据 5 / 生活 6 / 安全 5）：已合并 `06e776e5f`。
- 末批 60（技术 20 / 安全 20 / 智能 20）：已合并 `d8bdcc7d1`。

登记订正见主目录 `JARVIS-2.0-OPEN-SOURCE-REGISTER.md`
「候选登记订正：已合并状态」节。

## 入口排队（按用户价值）

每簇落地须网关 + Adapter + UI 三者在位、Space 负测、
定版双门、桌面 / 手机实拍，缺一不算接通；
入口落地前不冒充用户可用。

1. 安全簇【已落地 2026-12-23，merge 37129c8d2】：保险库姿态 / 钓鱼识别 / 权限审计 / 脱敏 / 灾备就绪
   + 安全 20（身份 / MFA / 会话 / 限流 / 供应链）
   → 设置 · 权限 / 保险库内页
2. 办公簇【已落地 2026-12-23，merge 526c1729d】：排期 / 会议纪要 / 文档批注 / 电子签名台账 /
   发票字段 / 名片 → 工作 · 文件与日程内页
3. 数据簇【已落地 2026-12-23】：报表 / 异常告警 / 竞品 / 市场情报 / 问卷
   → 工作 · 成果内页
4. 生活簇【已落地 2026-12-23】：旅行 / 购物比价 / 家庭预算 / 健康提醒 / 学习 / 关怀
   → 日程生活内页（健康 Bot 不可读不变）
5. 技术簇【已落地 2026-12-23】：功能开关 / 时区货币 / 断点续传 / 协作冲突 /
   边缘 / 容量 / 灰度 → 设置内页（灰度不绕正式包门）
6. 智能簇【已落地 2026-12-23】：
   决策 / 评分 / 风险 / 机会 / 复盘 / 澄清 / 冲突 /
   推荐 / 摘要 / 记忆整理 → 任务与员工内页
   （`auto_applied` 恒 False 不变）

首批 22（经营 / 创作 / 音乐 / 技术）入口同法排在对应簇后，
不重复造入口。

## 首批 16 本轮口径（2026-12-24，C 片登记）

首批经营 / 创作 / 音乐 16 项已逐项 live E2E 收官
（`scripts/candidate_first16_e2e.py`，41/41）。本轮 12 项接网关 +
界面（A/B 片在途），只标在途、不标完成；落地后由协调员终核分档：

- 网关面已通、界面入口在途 4：报价单 / 客户跟进 / 售后工单 /
  渠道分发（渠道默认无一 ready，未配凭证启用诚实拒绝不变）。
- 库级已通、网关 + 界面在途 8：合同到期提醒 / 供应商比价 /
  社媒排期（只排期不发布、恒审批门）/ 批量修图 / SEO 文章 /
  歌单 / 版权素材 / 编曲。
- 未建诚实登记 4，不排界面、不建假入口，触发条件逐项：
  1. 短视频剪辑：CAP-10 视频流水线暂缓，存量仅 Ken Burns 推镜
     （`src/media/video.py`）非剪辑面。触发：Hughes 重开视频生产
     或明确短视频需求，且 ffmpeg 构建许可核清后，MoviePy（MIT）/
     auto-editor（Unlicense）二选一隔离 POC。
  2. 直播助手：无直播代码、无推流面。触发：Hughes 明确直播需求，
     且推流目标 / 账号 / Key 齐备后，Owncast（MIT）外部独立部署
     POC；OBS（GPL-2.0）只作外部工具形态，不嵌入。
  3. 作曲：生成式权重许可未清（Magenta 旧 checkpoint 权重许可
     未写明、MusicGen 权重 CC-BY-NC 商用拒绝、Demucs 权重逐版
     说法冲突），未下载未集成；`solutions/industry/music/
     music_producer.py` 只是角色 / 流程模板，非作曲引擎。触发：
     选定权重许可逐件核清（代码许可 ≠ 权重许可 ≠ 素材许可）且
     POC 批准后，隔离 POC 先行，不直接集成。
  4. 混音：pedalboard（Spotify/JUCE）GPL-3.0 与专有包冲突，
     拒绝嵌入，未引入依赖。触发：真混音需求立项时只评估外部
     独立进程隔离形态并报 Hughes，不打包、不自动下载。

守卫：`tests/test_candidate_first16_unbuilt_guard.py` 断言
openapi 契约无 `/music` `/live` `/mixing` `/compose`
`/video-edit` 等假路由、依赖清单无 pedalboard 及未清权重引擎；
触发条件满足并真集成时，先更新登记表与守卫，再加路由 / 依赖。

登记计数：104 = 102 唯一项逐项有结论 + 2 重叠登记（脱敏 /
最小权限审计在安全 5 与安全 20 重复，随安全簇已验）；唯一项
分档随 A/B 落地后协调员终核，本节只写在途口径。

## 安全簇 6 项接通本轮口径（2026-12-24，C 片登记）

首批 16 已落地合并（integration `0a84f95dd`，网关 + 界面 12、
未建 4 诚实登记）。唯一 102 项中最后 6 项库级 / 判定面通过、
网关未接通，本轮 A 片接 `/v1/security/*` 网关面、B 片接界面
入口、C 片登记对账；A/B 在途，只标本轮口径，分档随三片合并后
协调员终核生效，不提前标完成：

- 判定面过、状态面本轮接通 3：会话注册表
  `/v1/security/sessions*`（只存 sha256 哈希
  `stored=sha256_hash_only`，`session_id` 仅创建时返回一次、
  列表不回显，Space 隔离）；签名验证 HMAC
  `/v1/security/hmac/sign|verify`（密钥只从保险库按名取
  `key_source=vault`、`key_echoed=false`，不接受请求传密钥，
  对称 HMAC 非数字签名证书）；设计为防篡改的候选审计链
  `/v1/security/audit-chain*`（运行时完整性当前 UNVERIFIED，
  `runtime_audit_trail=false`、`offsite_copy=false`，
  不冒充运行时审计权威与外部存证，敏感字段 422 不回显）。
- 库级过、网关本轮接通 3：硬件钥匙账本
  `/v1/security/hardware-keys*`（只存公钥指纹，
  `webauthn_ceremony=false`、`private_key_stored=false`，
  私钥材料 422 不回显，不冒充真 WebAuthn 仪式）；隐私计算
  预算 `/v1/security/privacy-budget*`（拉普拉斯计数，
  `formal_guarantee=false` 不冒充形式化保证，小格抑制、
  预算超支 fail-closed、原始计数不回显）；分级限流
  `/v1/security/rate-limit/*`（网关进程内令牌桶，
  `scope=gateway_process`、`distributed=false`、
  `resets_on_restart=true`，非全局 / 分布式限流）。
  状态持久化：会话哈希 / 硬件钥匙台账 / 隐私预算 / 审计链落
  数据目录 JSON（`persistence=data_dir_json`），限流进程内
  重启清零如实标注；全部 Owner 专属，401/403/404/422 负例
  与契约一致。
- 接通后 overview `not_exposed` 不再含 6 项标识
  （`hardware_key_registry` / `session_registry` /
  `privacy_budget_dp` / `tiered_rate_limiter` /
  `hmac_verify_needs_vault_key` / `audit_chain_append`），
  由守卫锁定，登记与实盘不一致即红。
- 未建 4 诚实登记不变（短视频 CAP-10 暂缓 / 直播待 Hughes
  需求 + 账号 / 作曲权重许可未清 / 混音 pedalboard GPL 拒绝），
  触发条件见上节，不排界面、不建假入口。

计数对账（唯一 102 项）：网关 E2E 76 -> 82、库级未接
6 -> 0、存量权威 16、未建 4，82 + 0 + 16 + 4 = 102，余 0；
登记 104 = 102 唯一 + 2 重叠（脱敏 / 最小权限审计）不变。
守卫：`tests/test_candidate_security6_register_guard.py` 断言
6 项 `/v1/security/*` 路由存在、overview `not_exposed` 不再含
6 项、未建 4 无假路由、本节计数口径在位；三片合并后须全过，
任一项下线 / 改名先更新登记表与守卫再改路由。
主登记表 `JARVIS-2.0-OPEN-SOURCE-REGISTER.md`（主目录权威）
同步本轮节，本文件为仓库内镜像，两处同口径。

## 存量权威 16 深 live + 界面入口核查本轮口径（2026-12-24，C 片登记）

基线 integration `762c855d6`（安全簇 6 接通合并后）。唯一 102
分档现状：网关 82、库级未接 0、存量权威 16、未建 4。存量 16
此前只做在位核实（技术簇 overview 登记 + 路径实盘，服务器监控
另 health/metrics 真调用），未深度 live。本轮三片并行：A 深 live
真调用 16 项（隔离网关/权威路径真执行、负例、真缺陷修后端）、
B 界面入口核查 + 缺入口补（定版/令牌/双端实拍，未连接诚实）、
C 登记对账 + 守卫。A/B 在途，本节只标本轮轮次与在途口径，
不预先冒充已验细节、不提前标完成；逐项结论与分档随 A/B 落地
后协调员终核生效，终核前存量 16 分档不变。

存量 16 名单与构成（retained 登记 13 + 另 3）：

- 技术簇 overview retained 登记 13：性能调优 / 灾备演练 /
  离线同步 / 插件沙箱 / 链路追踪 / 混沌测试 / 数据迁移 /
  消息队列 / 全文搜索 / 向量搜索 / 断点恢复 / 热更新 / 国际化
  （唯一权威登记在 `src/gateway/tech_cluster_api.py` RETAINED，
  不在本面重造入口；retained 另含 tus_transport / tech_ops
  两项已接通面登记，不在存量 16 计数内）。
- 另 3：代码审查 / 自动测试 / 服务器监控（health/metrics 面，
  metrics 专用令牌 fail-closed 口径不变）。

计数对账（唯一 102 项）不变：82 + 0 + 16 + 4 = 102，余 0；
登记 104 = 102 唯一 + 2 重叠（脱敏 / 最小权限审计）不变。
本轮不改分档：深 live 与界面入口核查的结论只在协调员终核后
写入登记，任一项结论变化先更新登记表与守卫再改口径。

未建 4 诚实登记不变（短视频 CAP-10 暂缓 / 直播待 Hughes
需求 + 账号 / 作曲权重许可未清 / 混音 pedalboard GPL 拒绝），
触发条件见首批 16 节逐项，不排界面、不建假入口，本轮不动。

守卫：`tests/test_candidate_stock16_register_guard.py` 断言
计数式不漂移、retained 13 逐项登记且 authority 非空、retained
多出项恰好 tus_transport/tech_ops、服务器监控面 `/v1/metrics`
在 openapi 契约中、未建 4 无假路由且触发条件登记在位、本节
16 项名单与在途口径在位；任一项下线/改名/分档变化，先更新
登记表与守卫再改代码。主登记表
`JARVIS-2.0-OPEN-SOURCE-REGISTER.md`（主目录权威）同步本轮节，
本文件为仓库内镜像，两处同口径。

## 开源队列复核 C 片：未建 4 + 架构触发逐项（2026-12-25）

基线 integration/jarvis-2.0 `4d4775cc5` 实盘复核。口径：触发
满足才隔离 POC/集成；Hughes 需求/账号/花费类触发未满足绝不
假做；高风险许可证不擅自引入。计数不变 82+0+16+4=102。

未建 4（触发均未满足，维持诚实登记、无假路由无假依赖）：
1. 短视频剪辑：CAP-10 暂缓未解除（Hughes 未重开视频生产/
   未明确短视频需求），ffmpeg 构建许可未核清。MoviePy MIT /
   auto-editor Unlicense 均未引入，存量仅 Ken Burns 推镜。
2. 直播助手：Hughes 未明确直播需求，推流目标/账号/Key 未
   齐备。Owncast MIT 未引入，OBS GPL-2.0 外部形态不变。
3. 作曲：生成式权重许可仍未逐件核清且 POC 未批准
   （Magenta 旧 checkpoint 未写明、MusicGen CC-BY-NC 商用
   拒绝、Demucs 逐版冲突），未下载未集成。
4. 混音：真混音需求未立项，pedalboard GPL-3.0 拒绝嵌入
   不变，未打包未自动下载；立项时只评估外部独立进程并报
   Hughes。

架构补强 16 + sqlite-vec（逐项触发结论）：
- 离线同步 cr-sqlite MIT：多机同表写未批准，触发未满足；
  SQLite 单权威 + pycrdt MIT 冲突合并已在位，不引入。
- 插件沙箱 Extism BSD-3 / Wasmtime Apache-2.0：纯计算
  第三方插件需求未立项，触发未满足；现有沙箱策略权威
  （能力清单默认拒绝）不变，不引入第二沙箱运行时。
- 链路追踪 OpenTelemetry Apache-2.0：B 已接线（api/sdk/
  exporter 在依赖清单），Collector/Jaeger H 暂缓不变。
- 消息队列 NATS JetStream Apache-2.0：单机本地优先，
  多机/消息丢失实测证据无，JetStream 触发未满足；EventBus +
  LocalScheduler + SQLite outbox 唯一权威不变。nats-py 客户端库
  2026-12-30 Hughes 热门令已真集成（src/common/nats_url.py
  单出口、oss-registry 登记），只作客户端形状判定，不接管队列。
- 灰度/热更新 Velopack MIT：正式包未过 Hughes 验收门，
  通道 POC 触发未满足；signed updater 唯一权威不变，
  替换不并存口径不变，不动 releases/latest。
- 特性开关 OpenFeature Apache-2.0 语义 C：薄切片已落地
  （Space 作用域、默认关、flag 不绕审批），不引第二开关库。
- 容量规划 Locust MIT / 混沌 Toxiproxy MIT / 性能
  hyperfine·py-spy·Lighthouse：B 开发期登记，未随包引入；
  容量硬闸薄切片已落地。真压测/故障注入需求出现时开发期
  隔离使用，不进运行期依赖。
- 数据迁移 Atlas Community Apache-2.0：只读漂移 POC 触发
  未满足（无漂移实测需求），标准二进制 H 禁用不变；
  Alembic MIT 单权威不变。
- 实时协作 Yjs MIT / Hocuspocus MIT：单用户本地优先，
  多人同编需求未立项，触发未满足；版本向量判定薄切片
  已落地，@y/redis AGPL 严禁不变。
- 断点续传 tus MIT 语义 B：判定层薄切片已落地，HTTP 面
  归网关排队（界面/网关单一负责人），tusd 独立进程 G 不变。
- 国际化 i18next MIT：第二语言未立项，触发未满足；英文
  词典 A 保留，不双维护目录。
- 边缘/本地推理 llama.cpp MIT：已真集成（可选 extra
  `local-model` 的 llama-cpp-python，不进运行期依赖；
  GGUF 权重不进仓不随包、用户自备，未装/未下模型如实
  分档 engine_missing/model_missing）。本机未装引擎、无
  权重文件，真推理未验；云边缘花费/出境 H 不变。
- 容灾 Litestream Apache-2.0：RPO 未明确，触发未满足；
  restic+age 唯一备份权威不变，云目标转 H 须 Hughes 批准。
- 向量搜索 sqlite-vec MIT/Apache-2.0：规模触发实测——
  标量逐行打分 512 维合成基准 1000 chunk 约 0.8s、
  5000 约 4.6s（共享 CPU 高载，相对值），p95>200ms 线
  已越；但 chunk 规模未越 5 万且 sqlite-vec 仍 alpha、
  Windows 打包未验。先在既有 numpy 余弦唯一权威内加
  批量矩阵路径（逐行等价、损坏行 fail-closed，实测
  1000 chunk 约 125ms），零新依赖不立第二检索权威；
  规模真越 5 万再按登记触发隔离 POC。探针另查真缺陷：
  标量余弦对超大 int 损坏行抛 OverflowError 崩检索，
  已修 fail-closed。

守卫：`tests/test_oss_queue_recheck_c_20261225.py` 断言
未建 4 与未触发架构件不进依赖清单、llama-cpp-python 只在
可选 extra、本节逐项登记在位、批量余弦与标量逐行等价
（含损坏行/极值）且向量检索走批量路径。任一触发满足并
真集成时，先更新登记表与守卫，再加依赖/路由。

## 触发队列 B 片复核：架构触发 + 未建 4（2026-12-25）

基线 integration/jarvis-2.0 `414ce1474`（派单基线 `477da4e15`
后仅 ci-dc 红修复合并，与本片无关）实盘复核上节 C 片结论。
计数不变 82+0+16+4=102。口径不变：触发满足才集成；
Hughes 需求/账号/花费类未满足不假做；高风险许可证不嵌入；
不改界面/固定名/staging/releases/latest/enterprise。

未建 4（4/4 触发仍未满足，维持诚实登记）：
1. 短视频剪辑：CAP-10 暂缓未解除，无 Hughes 重开/需求证据；
   MoviePy/auto-editor 未进任何依赖清单，openapi 无假路由
   （未建守卫 3 passed 实测）。
2. 直播助手：需求/推流账号/Key 仍未齐备；Owncast 未引入，
   OBS GPL-2.0 只作外部形态。
3. 作曲：权重许可仍未逐件核清、POC 未批准；Magenta/
   MusicGen/Demucs 未引入未下载，MusicGen CC-BY-NC 拒绝不变。
4. 混音：需求未立项；pedalboard GPL-3.0 拒绝嵌入不变。

架构 16 + sqlite-vec（逐项，1 项登记纠正、余维持）：
- cr-sqlite / Extism·Wasmtime / NATS JetStream / Velopack / Atlas /
  Yjs·Hocuspocus / Litestream：触发证据仍无（多机同写、
  第三方纯计算插件、多机消息、正式包验收、迁移漂移、
  多人同编、RPO 均未立项/未批准），均未进依赖清单
  （nats-py 客户端库除外，见上），
  存量唯一权威（SQLite+pycrdt、沙箱策略、EventBus+outbox、
  signed updater、Alembic、版本向量、restic+age）不变。
- OpenTelemetry：已接线维持（api/sdk/exporter/instrumentation
  钉版在 pyproject 与 requirements 锁，1.45.2）。
- OpenFeature / tus：语义薄切片已落地维持，不引第二开关/
  续传库；本轮守卫补覆盖 openfeature、tuspy、@tus 等包名，
  防未登记先引入。
- Locust / Toxiproxy / hyperfine·py-spy·Lighthouse：开发期
  登记维持，未进运行期/dev 清单；守卫补覆盖 locust、
  toxiproxy、py-spy，触发出现时先登记再隔离使用。
- i18next（登记纠正，真缺陷）：C 片记「第二语言未立项、
  不引入」与实盘不符——界面线早已真集成 i18next 26.3.4
  （frontend/package.json 精确钉版，`i18n.ts` 唯一 i18n
  核心，zh-CN/en 双语，NOTICE.md 已声明 MIT），缺的只是
  oss-registry.yaml 条目与守卫覆盖。本轮补登记条目
  （frontend/shipped）并在守卫钉死钉版与登记在位；
  第三语言仍未立项，不双维护目录。不改界面代码。
- llama.cpp：可选 extra `local-model` 真集成维持，权重
  不进仓；本机无引擎无权重，真推理仍未验。
- sqlite-vec：规模触发仍未越 5 万 chunk（无生产规模实测
  证据越线），numpy 批量余弦唯一权威维持，alpha/Windows
  打包未验不变；不引入。

守卫：`tests/test_oss_queue_recheck_c_20261225.py` 扩
FORBIDDEN_DEPS（openfeature/tuspy/@tus/locust/toxiproxy/
py-spy/atlas 等未触发件）+ i18next 钉版/登记断言 +
本节逐项在位断言。基线先行实测：C 片守卫 6 passed、
未建守卫 3 passed（稀疏树，2026-12-25）；改后复跑见
提交说明。未验：Windows 真机、llama 真推理、全量回归、
正式包/GPU/账号类触发。

## 纪律

- 一职责一权威，存量权威保留，后端薄切片不重造。
- Space 隔离 fail-closed；敏感动作审批门不变。
- 电子签名只记台账（`legally_signed` 恒 False）；
  灾备异地上传须 Hughes 批准（`uploaded` 恒 False）。
- 未验：Windows 真机、全量回归、真实样本 / 外部 POC。
