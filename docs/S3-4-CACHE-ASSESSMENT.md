# Jarvis S3-4 模型调用缓存接线评估

- 线：S3-4「管控」期 CACHE 线（只评估，不接线；生产代码零改动）
- 基线：worktree `YHD-s3-cache`，分支 `s3-4-cache`，基线提交 `e2d76be2dd7a526db588663950d5cb35b1fb6dbb`
- 评估日期：2026-11-22（厂商文档核实同日）
- 依据：定版规格第二节补核结论 1、第八节「Token 效率增量·附带评估小项」
- 证据文件：同目录 `measure_prefixes.py`（离线原型）、`measure-results.json`（实测输出）、`measure-stderr.txt`

## 0. 结论先行

**推荐：接「厂商 prompt caching」，不接两套本地缓存中的任何一套作为模型响应缓存。**

- 真正的大头收益在厂商侧前缀缓存：主聊天每轮都重发约 3,729 est. tokens 的静态前缀（系统提示 + 45 个工具的描述段），多轮/Bot 自循环形态下离线模拟的**可缓存输入占比 72–94%**，命中部分按厂商价目打 0.05–0.1 折（DeepSeek 命中价为未命中价的 1/50–1/30）。其中 OpenAI / DeepSeek / Moonshot / xAI 为**自动生效**——不需要接任何本地代码，需要的只是「前缀稳定性纪律 + usage 字段落账」；Anthropic 需在请求里加 `cache_control` 断点（一处 plumbing）；Google 隐式缓存自动生效但门槛最高（2,048/4,096 tokens），当前静态前缀 3,729 tokens 对 Gemini 3+ 单独不够、需靠历史增长越过门槛。
- 本地两套缓存解决的是另一个问题（重复**完整请求**的响应复用）。实证：聊天/Bot 流量里完整 prompt 几乎永不逐字重复（历史逐轮增长），精确命中潜力结构性 ≈ 0；语义缓存（prompt_cache.py 的 SemanticCache）用字符 n-gram 伪 embedding 做 0.9 阈值匹配，误命中即返回**别人的旧答案**，风险收益比不合格。**两套都不建议接模型调用路径**；`src/performance/cache.py` 可保留作通用 KV（其现有定位），`prompt_cache.py` 建议标注弃用/冻结，避免后人误接。
- 前置条件（详见 §6）：① usage 账本先扩 cached/write token 字段，否则账本会把折扣价 token 按全价记账、成本路由算错账；② 前缀稳定性整改（把每轮变化的画像/规矩/few-shot 段移到静态前缀之后、或接受其后段不缓存）；③ Anthropic 断点只加在静态前缀末尾一块。

---

## 1. 两套实现盘点

### 1.1 `src/performance/cache.py`（660 行）——通用 KV 缓存，不是模型缓存

| 项 | 实证 |
|---|---|
| 缓存什么 | 任意 `key:str → value:Any`。`LRUCache`（L40，内存，默认 128 条）、`DiskCache`（L164，JSON 文件/键，sha256 文件名）、`RedisCacheTier`（L307，guarded import + 可注入 client）、`MultiTierCache`（L419，memory→redis→disk 真级联，低层命中回填内存 L472 `get`）、`BatchCache`（L623） |
| 键设计 | **无键设计**：键完全由调用方自定字符串，本模块不生成、不命名空间化（无 user/model/参数维度）。对模型调用而言等于「没有键方案」 |
| 失效策略 | TTL（条目级 `expiry`，`CacheEntry` 见 `cache_models.py` L28 起）+ LRU 淘汰（`LRUCache.put` L78）+ 手动 `delete/clear/cleanup`；redis/disk 层 TTL 随条目存绝对过期时间 |
| 质量 | Phase 8 重写后三层皆真实现，未启用层写入抛 `CacheTierUnavailableError`（L32）不假装成功——工程质量合格。**一处潜伏缺陷**：`LRUCache.put` L103–112，更新已存在键时分支内已 `order.append(key)`，随后无条件段又 `append` 一次，`order` 列表出现重复项，长期更新同一键会污染 LRU 顺序（淘汰时可能弹出已不在缓存的键、顺序表无限膨胀）。接任何高频更新场景前应先修 |
| 生产调用方 | **零**。全仓 grep：生产代码中仅 `src/performance/benchmarks.py` L187/L215 在基准函数里用 `LRUCache` 自测；其余引用全在 `tests/performance/test_multitier_cache.py`。模块自述（L47–50 注释）亦承认 BatchCache 曾「zero callers and zero tests」 |

### 1.2 `src/model_gateway/prompt_cache.py`（1,136 行）——名义上的模型响应缓存

| 项 | 实证 |
|---|---|
| 缓存什么 | prompt→response：`MemoryCache`（L145，LRU/LFU/FIFO + TTL，默认 10,000 条/100 MB/1 h）、`DiskCache`（L365，**pickle** 序列化落盘，默认 24 h TTL）、`SemanticCache`（L539）、门面 `PromptCache`（L721，memory→disk 两级 + 语义） |
| 键设计 | 精确键 = `sha256(prompt \| model_id \| params_hash)`（`query` L903、`put` L944）；`model_id`/`params_hash` 均为**可选**参数，调用方不传即跨模型/跨参数串味。键不含 system prompt、温度以外的采样参数全靠调用方自觉打包进 `params_hash`，无强制 |
| 语义匹配 | 无 embedding_fn 时用字符 n-gram 哈希伪向量（L580 起 `_embed`，128 维按字符位置 md5 撒点）+ 余弦相似，阈值默认 0.9。这不是语义相似度：改几个字的问题可能高分命中、真同义改写可能低分。**命中即直接返回缓存的旧 response**（`query` 语义分支），无任何新鲜度/来源校验 |
| 失效策略 | TTL + 淘汰策略枚举（L34）；`invalidate_pattern`（L1054）只扫内存层且按**键的子串**匹配——键是 sha256 十六进制串，按 prompt 文本 pattern 永远匹配不到，等于无效 API；`warm_from_disk`（L1019）自述是占位：只数文件数不真加载 |
| 安全 | DiskCache 用 `pickle.load` 读缓存目录文件（L397 起 `get`）——缓存目录一旦被写入恶意 pickle 即代码执行；且缓存文件含完整 prompt/response 明文落盘 |
| 生产调用方 | **零**。全仓 grep：`PromptCache/MemoryCache/SemanticCache` 的引用只出现在 `tests/test_model_gateway_deep.py`（L38 导入、L578 起测试类）与 `tests/test_model_mlops.py`（L747 起）。`src/model_gateway/__init__.py`、`router.py`、`provider_adapter.py`、`model_router.py` 均无引用（本线 grep 实证为空） |
| 旁证 | `src/model_gateway/cost_optimizer.py` 有 cache_hit 记账字段（L56/L227）与「No cache hits detected. Implementing semantic caching…」的建议文案（L584–592）——只是统计与话术，从未与任何真缓存相连 |

### 1.3 接线断点在哪（为什么是零）

真实模型调用路径是 `src/ai/liuhao.py`（`_build_messages` L1598 起组装 messages）→ `src/ai/providers.py` 的各 Provider（`OpenAIProvider` L2725、`AnthropicProvider` L3108、`GoogleProvider` L3268、`OllamaProvider` L3393、`MoonshotProvider` L3617、`DeepSeekProvider` L3731，Failover 在 L2394）。断点共四处：

1. **没有拦截点**：providers 的 `generate/generate_with_retry` 前后没有任何 cache 查询/回填钩子；`src/ai/model_router.py`（V9 路由）与 Failover 链也不查缓存。
2. **两套缓存不在同一层**：`model_gateway/` 是与 `src/ai/` 平行的另一套网关代码（provider_adapter 把 messages 格式化成 prompt 字符串，L288），主聊天路径根本不经过它——prompt_cache 接的是一个非生产网关。
3. **厂商侧字段全缺**：全仓 grep `cache_control / cached_tokens / prompt_cache_hit_tokens / cache_creation` 在 `src/` 生产代码中**零命中**（仅 `src/gateway/console_static.py` 的 HTTP 静态文件 Cache-Control，无关）。各 Provider 既不发送缓存标记，也不解析 usage 中的缓存字段。
4. **账本装不下**：`providers.py` `_usage_counts`（L1299）只取 `(prompt_tokens, completion_tokens)` 两数，`_note_usage`（L1867）→ `usage_meter.report_usage(model, in, out)` 三元组上报。厂商返回的 cached/write token 数在入口就被丢弃——即便厂商自动命中在省钱，账本也看不见、按全量 prompt_tokens 估价（见 §5.4）。

---

## 2. 可受益面测算（代码实证 + 离线原型）

测算方法：用仓库唯一 token 估算口径 `src/ai/context_budget.py:estimate_tokens`（L126，CJK≈1 token/字、ASCII≈4 字/token，上界倾向），实测各固定文本块；再用厂商官方最小前缀门槛做离线命中模拟（脚本与原始输出见证据目录）。**注意：仓库内无生产请求日志，真实流量分布不可测——以下量级是「形状模拟的上界」，不是实测命中率。**

### 2.1 静态前缀实测（主聊天路径）

| 块 | 出处 | 字符 | est. tokens |
|---|---|---|---|
| 基础系统提示 | `liuhao.py` L101 `_SYSTEM_PROMPT_TEMPLATE` / `build_system_prompt()` L118 | 342 | **312** |
| 工具描述段（45 个工具） | `kernel_tools.py` `build_tool_prompt` L2408，经 `liuhao.py` L776 拼到 system prompt 尾部 | 5,792 | **3,418** |
| **静态前缀合计** | 每轮 `_build_messages` 必发、逐字不变 | 6,134 | **3,729** |
| 规划器系统提示 | `planner/prompts.py` L30 | 1,024 | 483（单独低于全部厂商门槛，只能随其请求体其他固定段合并看） |

关键结构事实：

- **没有原生 tool schema 数组**：工具以纯文本描述段进 system prompt（`build_tool_prompt` 生成「- 工具名: 描述」列表）。所以「工具 schema 可缓存」在本仓等价于「系统提示后半段可缓存」，不需要单独机制。
- **每轮变化的段排在静态段之后、但彼此交错**：`_build_messages`（L1610 起）在静态 system_content 后追加 ① KAREN 用户画像摘要（有画像时）② 机主纠错规矩块（每轮动态读）③ 早期历史摘要；蒸馏 few-shot 块（`distill.py` L484：Top-K=3、上限 4,000 字符≈至多 ~4,000 tokens）由 `fewshot_prompt`（L548）**临时拼到 system_prompt 末尾**，内容按本轮 message 检索、逐轮不同。前缀缓存按「最长相同前缀」命中：静态 3,729 tokens 段不受其后变化影响（前提是断点/边界落在静态段末尾）；画像/规矩/few-shot 段本身逐轮变，不可缓存且会截断其后历史部分的缓存连续性（Anthropic 的 tools→system→messages 层级失效规则下，system 段变化使 messages 段缓存一并失效——见 §3 Anthropic 行注）。
- Bot/员工侧：`employee.py` L163 `full_prompt = system_prompt + Task:`、领域模板人设（`domain_templates.py`，每模板约百余字）量级太小，单独不构成可缓存前缀；其收益来自与主前缀相同的「静态段 + 重复调用」形状（自循环领活→执行→再领活）。

### 2.2 离线模拟结果（`measure-results.json`）

模型假设：turn 1 写入前缀，后续 turn 可读「上一轮完整输入」这一已写前缀（最长匹配）；每轮新增 300 tokens（多轮）或任务后缀 100 tokens（重复调用）。结果（cached_tokens / total_input_tokens）：

| 形状 | OpenAI / Anthropic(1024 门槛) / DeepSeek / xAI / Moonshot | Google 2.5（2048） | Google 3+（4096） |
|---|---|---|---|
| 多轮聊天 10 轮 | **87.3%** | 87.3% | 72.1%（前几轮前缀未达门槛） |
| 同前缀重复任务 ×20（带历史增长模型） | **94.0%** | 94.0% | 77.4% |
| Bot 自循环同前缀调用 ×20（无历史增长） | **92.5%** | 92.5% | **0%**（静态前缀 3,729 < 4,096，永不达门槛） |

折算收益量级：以命中价为未命中价的 0.1 倍（多数厂商）计，多轮/自循环形状下**输入 token 费用可降至无缓存时的约 15–25%**（即输入侧省约 75–85%）；DeepSeek 命中价 1/50–1/30，省幅更大。输出 token 不受影响。**这是上界**：真实折损来自 ① TTL 过期（5 分钟级，Bot 轮次间隔大时命中率掉）② DeepSeek 的「完整缓存单元」规则比最长前缀更严（§3）③ 前缀被画像/规矩段污染时的截断。立项时应以「输入侧省 40–70%」为保守预期区间，而不是 85%。

### 2.3 本地响应缓存（精确/语义）的可受益面

- 精确：完整 prompt 逐字重复才命中。多轮聊天 prompt 逐轮增长、永不重复；Bot 任务每件不同。结构性命中率 ≈ 0，仅分类/判定类确定性子调用（如同一文本重复分类）可能重复——仓库内无日志可计数，量级判断为**可忽略**。
- 语义：理论上覆盖「问法不同、答案相同」，但 §1.2 的伪 embedding 使其本质是模糊字符串匹配，误命中代价是给出错误旧答案（见 §5.1）。**不计量其收益**。

---

## 3. 厂商 prompt caching 核实（2026-11-22 查官方文档）

厂商口径以仓库预设为准：`src/ai/model_config.py` `SUPPORTED_PROVIDERS`（L91–99）= openai / anthropic / google / ollama / moonshot / deepseek 六类 Provider 实现 + `src/ai/vendor_presets.py` L142 的 xAI/Grok 预设（走 OpenAI 兼容协议、无专用 Provider 类）。任务所列六家 = Anthropic / OpenAI / DeepSeek / Google / xAI / Moonshot；Ollama 为本地推理无厂商缓存概念，附注于表后。

| 厂商 | 支持 | 启用方式 | 计费口径（官方价目，核实日读数） | 最小前缀 / TTL 等约束 | 官方文档 |
|---|---|---|---|---|---|
| **Anthropic** | ✅ | 显式 `cache_control` 断点（至多 4 个）或顶层自动缓存；覆盖 tools→system→messages 前缀 | 写：5m TTL = 1.25× 输入价、1h = 2×；读（命中）= 0.1×（个别新模型 0.05×/0.025×）。例：Sonnet 4.5 输入 $3/MTok → 写 $3.75、读 $0.30 | 最小可缓存长度按模型：512（Fable/Opus 5 系、Sonnet 5.5、Haiku 5.5）/ 1,024（Opus 4.8、Sonnet 5/4.6/4.5 等）/ 2,048（Opus 4.7）/ 4,096（Opus 4.6/4.5、Haiku 4.5）；默认 TTL 5 分钟（命中刷新）、可选 1 小时；组织+工作区隔离；**system 段变化会使 messages 段缓存失效** | https://platform.claude.com/docs/en/build-with-claude/prompt-caching |
| **OpenAI** | ✅ | **默认自动**（支持模型全开），前缀精确匹配；新模型支持显式断点与 `prompt_cache_key` 路由 | 命中按各模型 cached-input 价：多为输入价 0.1×（gpt-5 系 90% off；gpt-4.1 0.25×、gpt-4o 0.5×）；GPT-5.6+ 显式写 1.25×（30m TTL），旧模型写不另收费 | 最小 1,024 tokens（GPT-5.6+ 明文；旧模型随请求设置），其后按 128-token 增量；命中数看 `usage.prompt_tokens_details.cached_tokens`；组织级隔离 | https://developers.openai.com/api/docs/guides/prompt-caching |
| **DeepSeek** | ✅ | **默认自动**（Context Caching on Disk），零代码 | 命中价独立价目：deepseek-flash $0.003（闲时）/ $0.006（忙时）每 MTok vs 未命中 $0.15/$0.30（1/50）；v4-pro $0.022/$0.044 vs $0.66/$1.32（1/30）；无写费、无存储费 | **规则最严**：缓存以「完整前缀单元」持久化（请求边界/公共前缀检测/固定间隔三处落盘），后续请求须**完整匹配一个已落盘单元**才命中，不是任意最长前缀；64 tokens 为存储单位，<64 不缓存；命中数看 `usage.prompt_cache_hit_tokens / prompt_cache_miss_tokens`；用户间隔离 | https://api-docs.deepseek.com/guides/kv_cache/ ；价目 https://api-docs.deepseek.com/quick_start/pricing/ |
| **Google (Gemini)** | ✅ | 隐式缓存 **2.5+ 默认自动**；显式缓存（`cachedContents`，generateContent API、3/2.5 系）可保证折扣但另付按小时存储费，Gemini 4 系与 Interactions API 不支持显式 | 隐式命中折扣随模型价目（Vertex 口径 90% off；显式 2.5+ 90%、2.0 75%）；显式另计存储费（按 cached tokens × TTL 小时） | 隐式最小：2,048（2.5 Flash/Pro）、4,096（3 系与 4 系）；显式 TTL 默认 1 小时；命中数看 `usage.total_cached_tokens` / `cachedContentTokenCount` | https://aistudio.google.com/docs/caching （Gemini API 文档·Context caching）；云口径 https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/context-cache/context-cache-overview |
| **xAI (Grok)** | ✅ | **自动**前缀缓存；官方强烈建议每会话带同一 `prompt_cache_key`（Responses）/ `x-grok-conv-id` 头（Chat Completions）把会话钉到同一服务器，否则常冷缓存未命中 | 命中按 cached-input 价：例 grok-4.7 输入 $2.00 → cached $0.50 每 MTok（200k 内；超 200k 翻倍档同比例） | 官方未给最小前缀长度；条目在单机上、负载下可被逐出，命中不保证；命中数看 `usage.input_tokens_details.cached_tokens`；编辑/重排早期条目即断前缀 | https://docs.x.ai/developers/model-capabilities/text/best-practices ；模型页 https://docs.x.ai/developers/grok-4-7 |
| **Moonshot (Kimi)** | ✅ | **自动**上下文缓存（implicit）；TTL 用 `prompt_cache_options`（Chat/Responses）或顶层 `cache_control`（Messages 兼容口）选 `5m`/`1h` | kimi-k3：未命中 $3.00、写 5m $3.00 / 1h $6.00、命中 $0.30 每 MTok（命中 = 未命中 1/10）；K2 系无写费（价目页口径） | 按 block 存储，**不足一个完整 block 的部分按未命中计**（block 粒度官方页未给 token 数）；TTL 首次写时锁定、命中免费续期；**组织（org）内共享、跨 org 隔离**；不可手动清缓存；命中/写数看 `usage.prompt_tokens_details.cached_tokens / cache_write_tokens` | https://platform.kimi.ai/docs/guide/context-caching |

附注——Ollama（仓库第六个 Provider 实现）：本地推理，无计费、无厂商 prompt caching；其 KV 前缀复用是推理引擎内部行为（同进程同模型连续请求天然受益），不在本评估接线范围。

**对本仓的直接推论**：六家中四家（OpenAI/DeepSeek/xAI/Moonshot）+ Google 隐式 = **自动生效型**：Jarvis 今天发往这些厂商的请求，只要前缀稳定就已经在产生（或有条件产生）命中——但 §1.3 断点 4 使账本看不见、也没人按 cached 价记账。Anthropic 是唯一需要请求侧改动的：其 Provider 现在把 system 拼成普通字符串发送，需改成带 `cache_control` 的 content block（或顶层自动缓存字段）。

---

## 4. 风险分析

### 4.1 陈旧答案
- 厂商前缀缓存**不缓存输出**（Anthropic 官方明示「response identical to what you would get without caching」；DeepSeek 官方明示输出仍实时生成、受 temperature 等影响）。接厂商缓存**无陈旧答案风险**。
- 本地响应缓存（prompt_cache.py）恰恰缓存输出：TTL 默认 1 h（磁盘 24 h），期间世界/数据变了仍返回旧答；语义命中更糟——问题不同也可能返回旧答。这是**否决本地响应缓存接线的主要理由**。

### 4.2 跨用户隔离
- 厂商侧：Anthropic 组织+工作区隔离、OpenAI 组织级、DeepSeek 用户隔离、Moonshot org 内共享跨 org 隔离——均为「同一 API 账号内共享」。Jarvis 是单机主系统、一个厂商账号打天下：**同一账号下不同 Bot/不同任务共享前缀缓存是预期行为**（前缀相同才命中，命中只省算力不串数据，因为后续 suffix 仍各自发送）。唯一注意：Moonshot/xAI 的 `prompt_cache_key`/会话钉扎应按会话隔离，避免无关会话被路由互扰（只影响命中率，不影响正确性）。
- 本地侧（若接 prompt_cache.py）：键无 principal/Bot 维度，A Bot 的响应可被 B Bot 命中——单机主场景下仍是数据分级问题：定版第八节有「敏感级只走可信通道」口径，本地响应缓存无分级维度，且 pickle 明文落盘与凭据纪律相冲。**隔离维度缺失是本地方案的第二个否决点。**

### 4.3 与 V9 成本路由 / Failover 的相互作用
- **缓存与厂商+模型绑定**：前缀缓存是 (厂商, 模型, 账号) 三元组内的状态。V9 按任务把请求路由到不同厂商/模型、Failover（`providers.py` L2394）在失败时换厂商/换 Key 重试——每次切换都使新目标上的缓存冷启动（首请求全价 + 写费）。影响是**收益折损而非正确性问题**：路由越跳跃，命中率越低。推论：① 成本路由的比价应把「预期缓存命中折扣」纳入有效单价，否则会系统性低估常驻厂商的真实成本优势、做出更跳跃的路由决策；② 同一会话/Bot 自循环应尽量钉住同一 (厂商, 模型)（与 xAI 官方 `prompt_cache_key` 建议同向）；③ Anthropic 写费 1.25×/2× 使「只发一次就 Failover 走」的前缀净亏 25–100% 写溢价，短命会话慎用 1h TTL。
- 推理深度 plumbing（S3-3 小项）与缓存的交叉：Anthropic 官方失效表指出 thinking/effort 参数变化会使 messages（个别模型含 tools/system）缓存失效——V9 hard 档切换 reasoning 参数时命中率会掉，接线时需把该参数纳入「前缀指纹」认知，不要误判为缓存故障。

### 4.4 Token 账本记账口径
- **受影响，且是接线前必须先修的一环**。现状 `_usage_counts`（providers.py L1299）只读 `prompt_tokens/completion_tokens`：OpenAI/DeepSeek 的 `prompt_tokens` 是**含命中部分的总量**，若账本按未命中价 × 总量估价，将**高估**成本（钱已省、账没省），V9 路由与周度 token 报告都会被误导；Anthropic 的 `input_tokens` 则**不含** cache read/write 部分，若只记它将**低估**输入量。三家口径互不一致，必须逐厂商归一化：账本至少扩为 (未命中输入, 缓存读, 缓存写, 输出) 四元，定价表按厂商价目分别计价（规格口径「未定价记 unknown」继续适用）。在账本扩展落地前，厂商自动缓存可以先开（省的是真钱），但**不得**把账面数字当作已实现节省对外汇报。

### 4.5 其他
- TTL 与任务节律：默认 5 分钟级 TTL 对「晨间简报」这类日级例程无用（每次冷启）；对 Bot 自循环（分钟级连环调用）最友好。收益集中在高频面，不要按全站流量估。
- 前缀污染源：时间戳、随机 ID、每轮变的画像/规矩段若被排进前缀前段，会整段打穿缓存（Anthropic/Moonshot 官方均明示）。接线时需一次前缀审计：静态段内不得含动态字段（当前基础系统提示与工具段经查为纯静态，合格；风险在画像/规矩/few-shot 的拼接位置）。

---

## 5. 离线原型测量说明

- 脚本：`measure_prefixes.py`（证据目录，非仓库代码）。运行环境说明：仓库测试套件在本沙箱跑不起来（tools-venv 缺 `cryptography` 等依赖、系统 python 无 pytest），故原型用系统 python3 直接导入仓库模块实测文本块；`make_tools` 的惰性导入会拉起 FastAPI 网关包，原型以 stub 掉 `src.gateway.chat_tool_settings` 叶子模块（默认全启用）绕过，仅测字符串、不起服务。原始输出 `measure-results.json`，stderr 留 `measure-stderr.txt`。
- 模拟器假设与局限已写在 §2.2：最长前缀模型对 DeepSeek（完整单元规则）与 Moonshot（block 粒度）是上界；无真实流量，命中率数字是形状上界而非实测。

---

## 6. 明确建议

**接厂商 prompt caching（分两步），不接本地两套响应缓存。**

1. **第 0 步（零代码、立即成立）**：确认 OpenAI/DeepSeek/Moonshot/xAI/Google 隐式的自动命中现状——它们不需要接线，需要的是不破坏：冻结主聊天静态前缀的逐字稳定性（工具段排序、系统提示文案变更要意识到会整段失效一次），Bot 自循环钉住同一 (厂商, 模型)。
2. **第 1 步（小 plumbing，前置条件齐备后做）**：
   - 账本先行：`_usage_counts` 扩四元（未命中/缓存读/缓存写/输出），逐厂商解析 `cached_tokens` / `prompt_cache_hit_tokens` / `cache_read_input_tokens + cache_creation_input_tokens` / `total_cached_tokens`，定价表补 cached/write 价。**这是硬前置**，否则成本路由会被错误账面误导。
   - Anthropic：在静态前缀末尾加一个 `cache_control` 断点（5m TTL 起步）；system 段内的画像/规矩/few-shot 拼接位置整改——把逐轮变化段移到断点之后或 messages 段，避免 system 变化连带 messages 缓存失效。
   - xAI/Grok 预设：补 `prompt_cache_key` = 会话 ID（OpenAI 兼容通道加同名字段无害，可同时给 OpenAI 用）。
   - Google：不做显式缓存（门槛 32,768 级别与存储费不匹配本仓形状）；隐式顺其自然，靠多轮历史增长越过 4,096 门槛。
3. **不做**：`prompt_cache.py` 不接线，建议在文件头标注「未接线/不建议接模型路径（语义伪 embedding + pickle 落盘 + 无隔离维度）」或随 S3-5 收尾时删除，避免后人误用；`performance/cache.py` 保留通用定位，接任何高频更新场景前先修 L103–112 的 order 重复 append 缺陷。
4. **预计收益**：高频面（多轮聊天、Bot 自循环）输入 token 费用降至无缓存的约 15–25%（上界模拟），保守预期输入侧省 40–70%；全站口径取决于高频面占比，无流量日志前不报全站数字。延迟侧附带收益（官方口径 TTFT 显著下降），不在本线计量范围。

做不做的最终裁定按定版口径由主线/Hughes 定；本线职责到此为止：收益、风险、前置条件已说清，推荐为「接（厂商侧）」。
