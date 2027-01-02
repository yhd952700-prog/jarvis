# 自研逐面换开源盘面（Hughes 2026-12-31 19:54 PST 拍板）

口径：更狠——自研逐面换成熟开源与修红并行，不再排关键路径后。
每面直接用→轻量适配保留上游核心→确无合适拿审计证据才保留自研；
换一面删旧一面唯一权威不留补丁重叠；五条件全过才算换完
（真装整合/真跑/前端入口/配套同批 lock·NOTICE·SBOM·测试·文档/
推恢复分支 CI 对应 SHA 绿）；换一面报 Hughes 一面；
受限找替代/学设计，问授权最后。不合 main、不正式发布、不花钱；
删旧代码按换面清单同批（已批），删旧仓/worktree/正式数据另批。

## 实盘计数（2026-12-31 晚，基线恢复分支实查）

- 179 台账：155 审计 = 真交付 3（playwright-mcp/qdrant/duckdb）
  + 受限学设计 19 + 待给 133；24 对手另账待核。
- 台账已过期一处：待给 133 中至少 10 家已是 pyproject 真依赖
  （markitdown/docling-slim/mem0ai/langfuse/opik/e2b/graphiti-core/
  hindsight-client/sherpa-onnx/pywhispercpp），但五条件未逐家
  验齐（前端入口/CI 对应 SHA/QG），不销账，只标「已装待验」。
- pyproject 真依赖约 250 个，src/common 753 个模块（450 个
  *_value 判定面）——多数小面 2026-12-19~30 已换成熟库单出口
  （croniter/tenacity/limits/jsonschema/markdown-it/nh3/humanize/
  rapidfuzz/numpy/cachetools-LRU 等，pyproject 注释为据）。
- 剩余大自研面（按 Hughes 真用得上优先，逐面换）：
  1. 模型供应商路由（providers 自研）→ litellm（MIT）候选，
     重依赖+lock 再生大，须单独一批。
  2. 记忆抽取/召回 → mem0ai 已装待验，换面删自研抽取待核。
  3. Agent 评测 → deepeval/promptfoo 候选（真模型未接，
     NOT_VERIFIED 先行）。
  4. 浏览器/爬取 → browser-use/crawl4ai 候选（playwright 已给）。
  5. 工作流持久化 → temporal/DBOS（DBOS 已装可选面待转正核）。
  6. 图表/图示前端 → echarts/mermaid/d3 候选（前端构建
     执行风险门待 Hughes 放行，不硬闯）。
  7. 向量/检索 → qdrant 已给；chroma/lancedb/faiss 不双权威，
     只核自研余面删除。
  8. 语音 → sherpa-onnx/faster-whisper 已装；funasr/whisper-cpp
     不双权威，只核自研余面。
  9. 可观测 → langfuse/opik/prometheus-client 已装待验。
  10. 安全扫描 → gitleaks/trivy 候选（CI 面先行）。
  其余 *_value 判定面多为产品契约外壳（形状判定），上游无
  等价物者保留并登记证据，不为换而换。

## 已换面记录（换一面报一面）

### 面 1：TTL 缓存 → cachetools（MIT）2026-12-31
- 换哪面：src/common/ttl_cache.py BoundedTtlDict 存储/过期/淘汰，
  integrations 13 个适配器 _cached_* 共用。内部面：
  网关/前端未引用这 13 个适配器；前端入口欠账（QG P2-3）
  已由 ttl-cache-check 补齐（reliability-ed6d7414c700）：
  通用工具面板动态列 catalog，Hughes 可点开预填示例真跑
  同一 BoundedTtlDict 隔离快进模拟，缺 cachetools 诚实
  503；CI 对应 SHA 未绿前仍不销五条件。
- 换哪家：cachetools 8.0.5（MIT，已在锁 requirements.txt、
  SBOM/NOTICE 在册，本批 NOTICE/pyproject 注释同批更新）。
- 删自研：手写 per-entry 时间戳表 _stamps、_prune_expired、
  _is_live、FIFO 淘汰循环全删；保留产品契约外壳（key/config/
  clock 判定、dict 形调用面）。文件约 268 行（外壳保留，行数基本不变），净行数不冒充
  成绩——删的是自研核心算法，外壳是契约不是第二实现。
- 证据：真装 cachetools==8.0.5 隔离真跑；新测 3 + 既有
  expiry/cap、adapter、ior、tamper 共 8 passed（--noconftest，
  本机 conftest OOM 旧况）；ruff 干净。CI 对应 SHA 待推公开验，
  未绿前本面标「已换待 CI」，不销五条件。
- 还剩：179 台账待给 133（其中已装待验 ≥10）、受限 19、
  对手 24；大自研面清单 10 项如上，下一面领模型路由评估或
  mem0 已装待验核销（QG 独立验收后定）。

### 面 2：记忆抽取/召回 → mem0（Apache-2.0）2026-12-31 核销
- 换哪面：src/knowledge/memory.py 记忆抽取/召回。298 唯一台账
  赢家 mem0+graphiti+hindsight 分工；本面只核 mem0。
- 实查：mem0ai 2.2.1 已锁（requirements/uv.lock/NOTICE/SBOM/
  LICENSE-INVENTORY 在册），Mem0Backend 适配层已接（遥测写死关、
  未配置模型 fail-closed 不连云、Space/user 后过滤）；但此前
  全部真实调用方 use_mem0=False，抽取从未真启用——「已装待验」
  属实，不销账。
- 本批真接线：use_mem0 默认 None=模型四件套
  （JARVIS_MEM0_LLM/EMBEDDER provider+model）配置齐自动启用
  mem0 抽取/召回，未配置本地后端，显式 False 强制关；员工/
  目标图两调用方改自动口径。删自研：无——InMemoryBackend
  子串召回是未配置模型时的本地兜底，删之即无模型不可用；
  kernels/memory 睡眠整理是唯一权威判定面，与 mem0 双真相
  风险登记，mem0 只作 knowledge 层抽取后端不夺权威。
- 证据：新测 3（配置齐自动开/显式关/部分配置关）+ 既有
  契约/遥测/守卫共 26 passed、1 skipped（本机未装 mem0ai，
  真签名子进程测在 CI 真装环境跑）；顺修测试隔离污染
  （哈希文件名未清致 4 红，修后全绿）。
- 五条件：配套同批 ✓；真装整合 △（锁齐、本机未装、CI 装）；
  真跑 △（契约替身真跑，LLM 抽取需真模型 NOT_VERIFIED）；
  前端入口 ✗（/v1/memory 是 account_memory 自研面，mem0
  状态 Hughes 点不到）；CI 对应 SHA ✗ 待推验。**不销账。**
- 还剩：待给 133（已装待验 ≥9）、受限 19、对手 24、
  大自研面 9 项；本面欠真模型抽取真跑+前端入口+CI 绿。
- QG 独立验收（5530234e2）：不销账，五条件 0/5 全闭，
  P0/P1 无，P2 两条（自动启用爆炸半径：配置错员工构造抛错；
  召回半边未接、真相三份 account_memory+kernels+knowledge），
  P3 三条（SBOM 在册无落盘证据——上行 SBOM 说法作废，
  只有 NOTICE/LICENSE-INVENTORY；five_pages 目录口径；
  显式 config 被忽略——已修：config dict 即启用意图）。
  销账还差真模型抽取+召回真跑、召回接提示词、前端状态入口、
  CI SHA 绿、SBOM 口径修正。

### 赢家先装（Hughes 2026-12-31 追加：没有重复也可以装）
- 25 面赢家盘点：已声明/已装 qdrant/tantivy/mem0/graphiti/
  hindsight/playwright/markitdown/docling/ollama/llama.cpp/
  sherpa-onnx/whisper/APScheduler/langfuse/altair/three/
  esbuild/vite/gitleaks/trivy(CI)/pika/kafka/nats/faststream/
  duckdb/技能合集；未装待逐家：chrome-devtools-mcp/crawl4ai
  选一/langgraph(已移除不回装)/litellm/funasr/temporal/
  promptfoo-deepeval 选一/echarts-chartjs 选一/tauri/
  keycloak-authentik 选一/infisical/github-mcp 预设/graphify
  已声明/restic-rclone/biome/polars。功能重复落选不装第二
  权威，受限找替代学设计；其余 298 中不重复真用得上逐家装。
- 本批装 biome 2.6.12（MIT OR Apache-2.0，JS 工具链赢家）：
  frontend devDependency + package-lock 再生 + biome.json +
  lint:biome 脚本，biome_status 口径同批更新。真跑/CI 终态
  待验（本机 86MB 二进制不落盘，CI 装），五条件未齐不销账。

### 面 3：模型网关 → litellm（MIT）审计裁定保留自研 2026-12-31
- 换哪面：src/ai/providers.py 模型供应商路由核心（5489 行，
  含守卫传输/故障转移/健康/取消/错误分类产品契约）。
- 实查证据（wheel 本体下载核）：litellm 1.116.0 MIT core
  （enterprise/ 分开授权永不拿），wheel 约 56MB、4965 文件；
  核心依赖 27 项含 cachetools<8（与面1 已锁 cachetools==8.0.5
  唯一 TTL 权威硬冲突）、boto3、tokenizers、huggingface-hub、
  aiohttp；completion() 签名无 httpx client/transport 注入点
  （仅 aiohttp shared_session），接为路由核心即绕过守卫传输
  （DNS 钉住/禁重定向/凭据隔离/私网拒绝），安全降级不可接受。
  旧版 1.100.5 虽无 cachetools 冲突，transport 注入缺失同在，
  且降版引入未审计面，不取。
- 裁定：确无合适成熟实现可无损替换（审计证据如上），保留
  自研路由唯一权威；litellm 维持钉版预置状态面
  （litellm-check 前端工具入口已在、只查状态不路由不读密钥、
  NOTICE 在册），不装核心、不双权威。删自研 0 行——不为换
  而换降安全。防复发守卫 tests/test_litellm_face3_audit.py。
- 五条件：不销账（未真装核心/未删自研）；本面以审计证据
  登记保留，待上游提供 transport 注入且依赖冲突解除再评。
- 还剩：大自研面 8 项（评测/浏览器/持久化/图表/向量余面/
  语音余面/可观测/安全扫描）；298 队列赢家63/不重复103/
  落选110/受限22 逐家装载另线推进。
- QG 独立验收打回补证（d75062f0f）：不销账口径合格，但
  「确无合适」证据不足——litellm 本体有模块级 client_session/
  aclient_session httpx 注入点（completion 签名无 transport
  参数属实，注入点在模块级），cachetools 冲突是解析冲突非
  硬冲突，数字口径修正为 wheel 58.3MB/核心唯一包 23/总声明
  132。结论收窄为「litellm 本批未证适合」，面3 仍未闭欠账，
  大自研面继续含模型网关。Hughes 追加令：上游整套官方包+
  官方用法、配套同批成熟开源、许可证允许直接整套用别埋雷。
  补证路线：CI runner 整套装 litellm==1.116.0+cachetools
  7.1.1 跑 scripts/litellm_guard_poc.py（tools-verify 步），
  实测各 provider 路径是否经注入守卫传输；本地磁盘配额
  Errno122 装不下，POC 终态以 CI run 为准，未绿不销账。
- POC 终态逐 provider 裁定（reliability-c607d7aff51e，2026-12-31）：
  tools-verify run 53087489924 success（head 9038ad816），CI runner
  整套装 litellm==1.116.0+cachetools==7.1.1 共装成功（解析冲突
  可解、但须降 cachetools 8.0.5→7.1.1，与面1 TTL 唯一权威降版
  冲突），scripts/litellm_guard_poc.py 注入模块级 client_session
  MockTransport 实测：openai/gpt-4o-mini ok=true 经注入守卫
  （hits 仅 api.openai.com/v1/chat/completions）；deepseek/
  deepseek-chat ok=false 未经注入 AuthenticationError；
  anthropic/claude-3-5-sonnet ok=false 未经注入
  AuthenticationError；ollama/llama3 ok=false 未经注入
  APIConnectionError。后三家绕过注入守卫走自有传输真实出网，
  接为路由核心即绕 DNS 钉住/禁重定向/凭据隔离/私网拒绝，
  安全降级不可接受。裁定：不整套采用，保留自研路由唯一权威，
  litellm 维持钉版预置状态面（enterprise/ 永不拿）；仅 OpenAI
  面可守卫不足以换面，双权威更不可。删自研 0 行，不销账；
  待上游全 provider 统一经注入传输且 cachetools 冲突解除再评。
  质量预检：守卫 tests/test_litellm_face3_audit.py 真跑见 commit。
- QG P1 返工双注入终态（reliability-c607d7aff51e，上段单注入
  裁定作废）：POC 改为同时注入 litellm.client_session（sync）+
  litellm.aclient_session（async）双 MockTransport 守卫，逐
  provider sync completion + async acompletion 各跑一遍、hits
  分开计数。tools-verify run 53108938551（head 9587c43f5）CI
  runner 整套装 litellm==1.116.0+cachetools==7.1.1（hash 钉版），
  litellm 步 success（整 run failure 系无关 echarts 步，不冒充
  全绿）。逐 provider hits：openai/gpt-4o-mini sync ok 经
  client_session（api.openai.com/v1/chat/completions）、async ok
  经 aclient_session（同 URL）——双注入点均活；deepseek/
  deepseek-chat sync+async 均零 hits AuthenticationError；
  anthropic/claude-3-5-sonnet sync+async 均零 hits
  AuthenticationError；ollama/llama3 sync+async 均零 hits
  APIConnectionError。后三家双模式均绕过双注入守卫走自有传输
  真实出网，证据至此完整（非单注入缺证）。裁定维持：不整套
  采用、保留自研路由唯一权威、litellm 钉版预置 status-only
  （enterprise/ 永不拿），另 cachetools 须降 8.0.5→7.1.1 与面1
  TTL 唯一权威冲突。删自研 0 行，不销账；待上游全 provider
  双模式统一经注入传输且 cachetools 冲突解除再评。守卫
  tests/test_litellm_face3_audit.py 4 passed（含双注入防复发
  断言，docstring 过时「无注入点」已修正）。QG 复审待派。
- Bifrost 替代面评估（litellm QG 关单后补货，2026-12-31）：
  maximhq/bifrost 官方仓 LICENSE 实读 Apache-2.0（GitHub API
  spdx 同；企业功能为独立商业构建、仓内无 enterprise 目录、
  永不拿）；形态是 Go 网关二进制/Docker 镜像（v2.10.0 镜像
  约125MB、digest 钉版见 scripts/bifrost_guard_poc.py），非
  Python 库，整套官方用法=config.json providers+OpenAI 兼容
  /v1/chat/completions（provider/model）+自带 Web UI/管理 API。
  守卫面源码实读（dev 分支 core/providers/utils ConfigureDialer/
  checkDialIP、core/network/ssrf.go）：provider dialer 先解析
  DNS、逐 IP 检查、再拨 IP 字面量（DNS 钉住等价、防 rebinding
  TOCTOU）；RFC1918 默认拒绝（allow_private_network 显式开才
  放行）、链路本地/未指定永远拒绝；openai/anthropic/deepseek/
  ollama 四家均 ConfigureProxy+ConfigureDialer 同一 dialer。
  与 Jarvis 守卫差：
  回环任意端口永远放行（Jarvis 仅 Ollama/本地推理端口）、无
  可信厂商主机名白名单层、无带 Key 只许 https、无 CGNAT/
  组播全拒口径（checkDialIP 只管未指定/链路本地/私网）、
  配 proxy 后 dial 检查跳过（代理侧解析）；凭据隔离更差——
  provider Key 进 Bifrost 进程与 config.db（无 encryption_key
  即明文）、请求日志/虚拟 Key/预算/自带 UI 皆第二治理面。
  本地网关形态守出网两条路：①Bifrost 直出（靠其 dialer，
  口径窄于 net_guard，安全降级）；②各 provider base_url 指
  Jarvis 本地守卫中继、Bifrost 只持假 Key（守卫不降，但
  Bifrost 只剩格式转换+重试/故障转移，与 providers.py 的
  健康/取消/错误分类/故障转移双权威，除非同批整删自研路由
  并把 Model Hub/每员工 Key/预算/Space 隔离改接 Bifrost
  config API——那是迁移工程非换面，且 Windows 侧多一个
  长驻进程/端口/config.db 生命周期与第二控制台形状冲突）。
  POC 真跑终态：tools-verify run 53112113926 success（head
  451b9fe83，含本评估 commit 07f1c75cc；runner docker 跑
  digest 钉版官方镜像 v2.10.0+本地 mock 上游，本机未装
  125MB 镜像）：openai/deepseek/anthropic 三家路由 ok
  （mock 收到 /openai/v1/chat/completions 带 Authorization、
  /deepseek/chat/completions 带 Authorization、/anthropic/
  v1/messages 带 x-api-key，假 Key 按 provider 形状发出）；
  mistral base_url 指向 RFC1918 10.255.255.1 默认拒绝
  （502「connection to private IP 10.255.255.1 is not
  allowed」，私网拒绝真跑成立）；groq 上游 302→/landed
  被跟随（landed 实 hit、回环目标、跟随请求已剥
  Authorization）——禁重定向不守，源码层 MakeRequestWith
  Context 未跟随的推断被真跑推翻、以真跑为准（dial 检查
  仍拦私网/链路本地重定向目标，但公网/回环重定向照跟，
  与 Jarvis follow_redirects=False 口径不符）。ollama
  路径、TLS SNI/证书、DNS rebinding 实拨未真跑，标
  NOT_VERIFIED（源码证据如上）。裁定：不选作面3
  替代（守卫口径窄+凭据面扩大+双权威/迁移成本），保留
  自研路由唯一权威；删自研 0 行，不销账。配套清单（若未来
  重评采用须同批）：镜像 digest 锁+NOTICE（Apache-2.0）+
  SBOM（Go 二进制面）+守卫/迁移测试+前端入口（Model Hub
  改接、隐藏第二 UI）+Windows 进程托管/升级回滚。防复发
  守卫 tests/test_bifrost_face3_audit.py。QG 验收待派。

### 面 4：浏览器 DevTools → chrome-devtools-mcp（BSD-3-Clause）2026-12-31
- 换哪面：Chrome DevTools 检查面（console/network/performance/
  snapshot）。实查无自研 DevTools 检查器可删——浏览器器官已是
  Playwright（Apache-2.0）唯一引擎，CDP 形状已归 cdp-use；
  删自研 0 行如实报，本面是官方整套真装真跑核销，不是替换。
- 整套官方用法：npx chrome-devtools-mcp@1.17.0 钉版+硬化参数
  （唯一权威 src/common/chrome_devtools_mcp.py：关统计/CrUX/
  JS 求值/文件导航、网络头脱敏、隔离 profile），MCP stdio
  官方协议 initialize+tools/list 真跑：本地 PASS，server
  chrome_devtools 1.17.0、36 工具（evaluate_script 不在列，
  硬化生效），未调任何浏览器工具、未连真实 profile。
  scripts/chrome_devtools_mcp_poc.py 同脚本入 tools-verify CI。
- 配套同批：预置 chrome-devtools（默认关、启用 Hughes 明示、
  活浏览器审批门）、text-tools chrome-devtools-check 前端入口、
  NOTICE 更新、守卫 tests/test_chrome_devtools_face4.py。
  SBOM 为 Python 面生成，npm 包不在册如实标。
- 五条件：真装✓（npx 官方包）真跑✓（本地握手 36 工具）
  入口✓（预置+check 工具，默认关）配套△（SBOM npm 未在册）
  CI 对应 SHA 待推公开终态。未齐不销账。
- 还剩：大自研面 8 项（含面3 litellm 未闭）；298 队列
  赢家63/不重复103/落选110/受限22 逐家装载。

### 面 5：评测断言 → promptfoo（MIT）选一 deepeval 落选 2026-12-31
- 选一证据：promptfoo 确定性断言（contains/is-json/regex/
  equals）官方 config+CLI 整套可无模型真跑、零花费、MIT、
  预置钉版 0.128.0+前端 promptfoo-check 入口+NOTICE 已在册；
  deepeval 指标以 LLM-as-judge 为主（无真模型跑不了整套，
  judge 默认面与无默认模型规矩反着）、36 依赖含 posthog、
  云平台默认面——落选登记不装第二评测权威，维持 status-only
  预置。真模型评测/garak 仍 NOT_VERIFIED。
- 换哪面：自研加权断言集判定 eval_value.judged_assertion_set/
  assertion_set_may_pass（零生产调用方）整块删除 77 行，
  审计守卫测同步换成面5守卫（删符号断言+套件形状），不留
  第二权威。断言权威归 promptfoo 官方整套：
  eval/promptfoo/promptfooconfig.yaml（echo provider、3 例
  确定性断言、无 llm-rubric/g-eval、无模型 provider）+
  scripts/promptfoo_eval_poc.py（钉版 PRESET_ARGS+遥测硬关
  单一权威，解析 promptfoo 自报 successes/failures）。
- 真跑：本机 npx 装 promptfoo 两次被挡如实记——npm cache 放
  /tmp tmpfs 吃内存 OOM 137；改 workspace cache 撞用户配额
  Errno 122 腐蚀安装，已清缓存。整套真跑走 tools-verify CI
  runner（litellm/biome 同先例），本地未绿不冒充。
- 配套同批：config+POC+tools-verify 步与 paths+NOTICE+
  promptfoo_status 面注+守卫测同批；SBOM 为 Python 面生成，
  npm 包不在册如实标 △。
- 五条件：真装△（CI runner 装，本地配额装不下）真跑△
  （CI POC 终态待验）入口✓（promptfoo-check 已在）
  配套△（SBOM npm 未在册）CI 对应 SHA 待推公开终态。
  未齐不销账。
- 还剩：大自研面 7 项（模型网关未闭/浏览器爬取/持久化/
  图表/向量余面/语音余面/可观测/安全扫描——评测面本批
  换毕待 CI）；298 队列赢家63/不重复103/落选110/受限22。
- QG 独立验收（903dae6a4）：不销账 1/5 闭合，P0/P1 无。
  修正口径：删行数 git 实删 75 行（非空 70）净 −69，非 77；
  deepeval「无真模型跑不了整套」过宽（亦有确定性指标），
  落选靠 judge 默认/posthog/云默认三条；评测面未全闭——
  eval_value 余 judged_metric_verdict/metric_case_may_pass/
  judged_online_sample/judged_experiment_run/
  experiments_may_compare 自研评测判定（零生产调用方）登记
  待逐个删/换，deepeval-check 入口仍在；大自研面计数含
  评测余面，不按「剩 7」报。POC 补 stats.errors 校验；
  oss-registry/status note 口径已同步。销账还差：dispatch
  tools-verify 本 SHA 绿（push 不触发）、SBOM npm 类目、
  剩余评测判定去留、入口能跑套件或明示 status 先例终态。
- CI 终态：tools-verify run 53089550739 @25d587e3d success，
  promptfoo 步绿（官方整套真装真跑闭合）。五条件更新：
  真装✓（CI runner）真跑✓ 入口✓（status 先例，点不到跑
  套件明示）配套△（SBOM npm 未在册）CI✓。仍不销账，
  欠 SBOM npm 类目+剩余评测判定去留+入口跑套件。
- 剩余评测判定去留已处置（2026-12-31 reliability 补队列
  reliability-bda71ac2c651）：judged_online_sample/
  online_sample_may_score/judged_metric_verdict/
  metric_case_may_pass/judged_experiment_run/
  experiments_may_compare 零生产调用方判定堆整删
  （eval_value 531→403 行），三审计守卫改删符号断言，
  cluster19 同步去引用；promptfoo 整套仍唯一断言权威。
  在线采样/指标方向/实验比较须真调用方+成熟上游整套
  才回，不留判定。面5 仍欠 SBOM npm+入口跑套件，不销账。
- 批次10 闭环补齐（2027-01-01 sbom-58b702349e76）：SBOM npm
  类目已由配套线补齐（promptfoo 0.128.0 MIT 在册）；入口跑
  套件本批接通——promptfoo-check 输入 run 经单一出口
  run_promptfoo_suite 真跑固定确定性套件（echo、无模型、
  不接受调用方 config/目标/provider），CI POC 改走同一
  runner 不留双实现；deepeval 复核无独立面（指标与 opik
  本地启发式+promptfoo llm-rubric 重叠），落选处置闭环：
  deepeval_status 预置模块+deepeval-check 入口删除、四类
  队列 1类→3类（63/110，总数 298 不变）、NOTICE/registry
  同批。五条件：真装✓（CI npx 官方包）真跑✓（tools-verify
  终态见本批 run）入口✓（run 真跑套件）配套✓（SBOM npm/
  NOTICE/registry/守卫同批）CI✓（tools-verify run
  53229041376 @d719f34e2 success，promptfoo 步绿，整 run
  4m27s 全步 success）。生产/真模型
  评测 NOT_VERIFIED（无真模型、模型评分须 Hughes 选 grader
  +批准）。面不销账，送 QG。
- 批次11 代码智能（2027-01-01 sbom-dcd20609db30）：
  context7 赢家闭环——@upstash/context7-mcp 4.9.22 MIT
  （LICENSE 逐字读官方 tarball，Copyright (c) 2021 Upstash,
  Inc.，unpacked 465862 字节）唯一库文档检索面；原预置未钉版
  是真缺口，本批钉版与单一出口 context7_status 同一 pin，
  context7-check 入口 probe 本机真启官方 MCP（initialize +
  tools/list 见 resolve-library-id/query-docs，无密钥、不发
  文档查询），CI POC 走同一 probe。托管索引闭源、文档查询
  联网须主人启用预置，托管查文档 NOT_VERIFIED，返回文档
  作不可信数据。codegraph 选一落选——@colbymchenry/
  codegraph 1.6.7 MIT（package.json 声明，npm 包内无
  LICENSE 文件，unpacked 1867271 字节，平台二进制
  optionalDependencies）整套官方真跑夹具通过（init 索引
  1 文件 3 节点 3 边、callers helper→main_entry、遥测
  CODEGRAPH_TELEMETRY=0 硬关），但 graphify 已是唯一
  Space 隔离代码图谱权威（发行锁随包、网关 API 在位），
  codegraph 遥测默认开+daemon/watcher+自动接线面不作
  第二权威，四类队列 1类→3类（62/111，总数 298 不变），
  无预置/入口可删零删除诚实。五条件（context7）：真装✓
  （CI npx 官方包）真跑✓（tools-verify 终态见本批 run）
  入口✓（probe 真启官方 MCP）配套✓（NOTICE/registry/
  守卫/队列同批，SBOM regen 1246 组件 context7-mcp 在册）
  CI✓（tools-verify run 53232582889 @1afa61415 success，
  codegraph+context7 步绿）。面不销账，送 QG。

### 面 6：图表 → Apache ECharts 6.1.0（Apache-2.0）2026-12-31
- 换哪面：chart_echarts_spec 只出规格 JSON 的假面（自研手拼
  option、从未真渲染）；用量岛 uPlot 1.6.32 已是设置图表权威
  不变，altair 规格面不变，本面只换工具图表渲染。
- 真跑选一：echarts 6.1.0 与 chart.js 4.5.1 同机真装实测——
  chart.js 需 canvas 上下文，headless node 报 can't acquire
  context 渲染不了（还需原生 canvas 依赖）；echarts 官方 SSR
  （init svg/ssr + setOption + renderToSVGString + dispose）
  无 DOM 真出 SVG。选 echarts 整套官方包，chart.js 落选不装
  第二权威。echarts node_modules 约 59MB 如实登记。
- 删自研：手拼 option 规格返回删（15 行），工具改走
  frontend/scripts/echarts-render.mjs 官方 SSR 真渲染 SVG
  落数据目录 charts/，未装 echarts 如实 unavailable 不拿
  规格冒充图表。校验外壳保留（产品契约）。
- 证据：本地真装 echarts 6.1.0，POC bar/line/pie 三图真
  渲染 SVG（3997/4247/3078 字节，标题在图内），坏输入拒绝；
  守卫测 test_echarts_face6.py。CI tools-verify 步同批。
- 配套同批：frontend/package.json 精确锁 6.1.0 +
  package-lock integrity（zrender BSD-3-Clause、tslib 0BSD
  传递在锁）+ NOTICE + oss-registry + POC + 守卫测；
  SBOM npm 类目未在册如实标 △（face5 同欠）。
- 五条件：真装✓（本地真装，CI runner 待终态）真跑✓
  入口✓（工具目录 chart_echarts_spec 已在，产出 SVG 文件）
  配套△（SBOM npm）CI 对应 SHA 待推公开终态。未齐不销账。
- 还剩：298 队列赢家63/不重复103/落选110/受限22；
  大自研面余浏览器爬取/持久化/向量余面/语音余面/可观测/
  安全扫描等逐面换。

- QG 独立验收（32763e77d）：不销账，无 P0/P1；真跑字节级
  复现 3997/4247/3078B，守卫 4 passed。P2：SBOM 缺
  echarts/zrender/tslib、入口权限元数据过期（已修：exec
  权限+描述改真渲染）、本地树未装 echarts 入口 unavailable
  打包包含未验。P3：chart.js 落选仓内无日志、CI POC 绕
  lock integrity、触发路径缺 lock（已补）。销账还差 CI
  终态绿+SBOM npm+打包包含验证。

### 面 7：浏览器爬取 → Scrapling 0.5.4（BSD-3-Clause）选一 crawl4ai 落选 2026-12-31
- 选一证据：crawl4ai 0.9.7（Apache-2.0）54 依赖含
  unclecode-litellm+自带 Playwright 栈，接为爬取核心即第二
  浏览器权威绕过审批/出口守卫，Markdown 与 Trafilatura/
  MarkItDown 重复；Scrapling 官方 Fetcher+adaptive Selector
  重定位整套正对自研重定位判定，BSD-3-Clause，HTTP fetcher
  不需另下浏览器。crawl4ai 维持 status-only 预置不装第二权威。
- 删自研：browser_value.judged_element_relocation+
  relocated_element_may_use 整块删 62 行（零生产调用方，
  仅审计守卫引用，守卫同步换面7口径不降标准）。
- 整套官方用法：scripts/scrapling_crawl_poc.py 本地
  127.0.0.1 双版 fixture，Fetcher.get+css(auto_save=True)
  后改版 css(adaptive=True) 重定位；无外站、无 stealth/
  anti-bot fetcher、无凭据。本地真装被 /tmp 512M+配额挡
  （Errno28），整套真跑走 tools-verify CI runner（face5
  先例），本地未绿不冒充。
- 配套同批：scrapling_status 钉版单出口+text-tools
  scrapling-check 前端入口+NOTICE+oss-registry+POC+
  tools-verify 步/paths+守卫测。SBOM Python 面未含
  scrapling（未打包 shipped:false）如实标 △。
- 五条件：真装△（CI runner 装）真跑△（CI POC 终态待验）
  入口✓（scrapling-check，status 先例）配套△（SBOM）
  CI 对应 SHA 待推公开终态。未齐不销账。
- 还剩：298 队列赢家63/不重复103/落选110/受限22；
  大自研面余持久化/向量余面/语音余面/可观测/安全扫描等。
- QG 独立验收（05b348a64）：不销账，P1 POC 用 css_first
  （上游 v0.4 已删）必挂、P2 Fetcher 默认 impersonate/
  stealthy_headers 与 stealth-off 文案不符。已修
  060e9f47b：css().first、显式关仿冒/隐身头、版本+普通
  选择必落空断言、守卫禁 css_first。
- CI 终态：tools-verify run 53093955212 @ea75f4fab，
  scrapling 步 success（hash 钉安装+POC 真跑：
  plain_after_change=False relocated_text='Jarvis Widget'
  PASS）；整 run failure 因 echarts 步导入链缺 structlog
  （face6 环境欠账，非本面）。五条件更新：真装✓（CI
  runner）真跑✓ 入口✓（status 先例）配套△（SBOM 未含、
  crawl4ai-check 落选入口并存、旧审计 doc 待标
  superseded）CI△（本面步绿、整 run 红在 echarts）。
  仍不销账。
- 落选清理 2026-12-31：crawl4ai-check 入口四处接线+
  src/common/crawl4ai_status.py+其守卫测整删，NOTICE/
  oss-registry 改落选登记，旧审计
  docs/CRAWL4AI-AUDIT-20261229.md 标 superseded；
  Scrapling 唯一爬取面，守卫防落选入口复活。配套△
  剩整 run CI 绿（SBOM 已含 scrapling excluded 组件）。
  仍不销账。

### 面 8：工作流持久化 → DBOS 3.9.0（MIT）选一 Temporal 落选 2026-12-31
- 选一证据：Temporal 须常驻 server 集群+第二工作流权威，
  与单机形态/engine-store 唯一权威冲突；DBOS 官方整套
  workflow/step checkpoint 嵌入式 SQLite system database，
  已是唯一 durable checkpoint 面（src/workflow/durable.py，
  engine 分段接线+Space 隔离+recovery-status 前端入口已在）。
  Temporal 不装第二权威。删自研 0 行如实报：手写
  checkpoint.py/试点壳此前已删，本面是整套真装真跑核销+
  配套补齐，不是新替换；engine/store 业务真相不删。
- 本批配套补齐：NOTICE 补 DBOS MIT+psycopg LGPL 登记（此前
  缺）、packaging/ci-dbos-poc-requirements.txt hash 钉版
  （uv.lock 闭包 12 包）、scripts/dbos_durable_poc.py 硬杀
  step2 重启续跑 step1 不重跑、tools-verify 步（echarts 步
  前，防 face6 环境红挡终态）+paths、守卫
  tests/test_dbos_face8.py 3 passed、ruff 干净。
- 本机未装 dbos（配额），POC 本地如实 FAIL 未装；整套真跑
  走 tools-verify CI runner（face5/7 先例）。
- 五条件：真装△（CI runner hash 钉装）真跑△（CI POC
  终态待验）入口✓（recovery-status+工作页 island，默认关
  JARVIS_DBOS_DURABLE 明示）配套△（SBOM 未含可选 extra
  dbos，如实标）CI 对应 SHA 待推公开终态。未齐不销账。
- 还剩：298 队列赢家63/不重复103/落选110/受限22；
  大自研面余向量余面/语音余面/可观测/安全扫描等。
- CI 终态：首跑 run 53094824916 @a67128a06 dbos 步红
  （POC import 链缺 jsonpointer，QG P1）；修 793ee7ed7
  按文件加载 durable.py 后 run 53095253262 dbos 步
  success（HARD KILL step2→重启 RESULT workflow-complete，
  steps=[step1,step2,step3] step1 不重跑 PASS）；整 run
  failure 因 echarts face6 步（已知环境欠账，非本面）。
  五条件更新：真装✓真跑✓入口✓配套△（SBOM 未含
  dbos/psycopg）CI△（本面步绿、整 run 红在 echarts）。
  QG 独立验收不销账（2✓/2△/1✗ 时点，P1 已修待复核）。
  仍不销账，欠 SBOM 纳入/明示排除口径+整 run 绿。

### 面 9：可观测 → OpenTelemetry 整套官方用法（Apache-2.0）2026-12-31
- 换哪面：自研 OTel 形状克隆 src/observability/models.py
  （Span/Metric/ScopeSpans 等 483 行）+ store.py（JSON
  ObservabilityStore 351 行）——第二权威、零生产调用方
  （仅测试/包面导出/文档示例引用），整块删除共 834 行。
  span/metric 真相唯一归 OTel 官方整套：opentelemetry-api/
  sdk/exporter-otlp/instrumentation-fastapi（pyproject 声明、
  requirements/uv.lock 钉版 1.45.2/0.66b2、SBOM 在册、NOTICE
  Apache-2.0），src/observability/tracing.py 官方用法
  TracerProvider/MeterProvider+BatchSpanProcessor/
  PeriodicExportingMetricReader+OTLP exporter（env 门
  OTEL_EXPORTER_OTLP_ENDPOINT 才出网）+FastAPIInstrumentor。
- 配套同批：包面 __init__ 只出 OTel 入口（setup/get/create/
  end/tracing_status）、Jarvis-O facade 同步、文档示例改
  create_span/tracing_status、旧 store 测试段删除/改指
  （atomic/persistence/observability-check/deadcode 守卫/
  framework mock/facade 代表符号）、守卫
  tests/test_otel_face9.py。observability_value 判定外壳保留
  （http_latency 在用，产品契约非第二实现）。
- 证据：新守卫 4 + atomic 2 + observability-check 1 =
  7 passed；deadcode 两守卫 + persistence 6 passed
  （--noconftest）；ruff 新文件干净、触碰面存量未增。
  本机 tools-venv 只有 opentelemetry-api、无 sdk，
  test_tracing_otel/fastapi_wire 18 skipped 如实标，
  整套真跑以 CI 真装环境终态为准，本地未绿不冒充。
- 五条件：真装✓（锁/SBOM/NOTICE 齐，CI 装）真跑△
  （本地守卫绿、SDK 真跑待 CI）入口✓（设置页链路追踪行
  读 /v1/observability/metrics tracing 块）配套✓
  CI 对应 SHA 待推公开终态。未齐不销账。
- 还剩：298 队列赢家63/不重复103/落选110/受限22；
  大自研面余向量余面/语音余面/安全扫描等逐面换；
  OTel logs 信号未接（日志导出含正文泄漏风险，未设
  默认导出，登记待单独评估不埋雷）。
- QG 独立验收（3c174eaea）：不销账 2✓/2△/1✗，P1 dedup
  check-n/o 两守卫漏改必红、P2 verify_p08 脚本断 import、
  P3 observability_value 文档口径。已修：三断言改 ==[]、
  脚本删 HC-03 段（12/12 checks passed）、文档口径更新；
  dedup+face9 守卫 8 passed。销账还差 CI 对应 SHA 终态绿
  （含 SDK 真跑 shard）。

## 面10 安全扫描 gitleaks/trivy 整套官方用法（2026-12-31）
- 实查：CI 已有 gitleaks 硬门 + trivy HIGH/CRITICAL 硬门，
  但钉版过期（gitleaks 8.24.3、trivy 0.42.0），本地
  pre-commit 无官方 gitleaks hook。整套换新钉版：
  gitleaks 8.30.1（MIT，官方 tarball sha256 校验，
  ci/ci-cd/tools-verify/security_gate 四面同钉）+
  trivy 0.77.0（Apache-2.0，官方镜像 digest 钉死，
  ci/ci-cd 同钉）+ 官方 pre-commit hook
  （gitleaks/gitleaks rev v8.30.1，git --pre-commit
  --redact --staged）。删自研 0 行如实报：本地 diff
  密钥面 leak_scan 是运行期单出口（诊断包/发布闸共用），
  非扫描器第二实现，不删；本面是过期钉版整套升级 +
  本地官方入口补齐。
- 证据：gitleaks 8.30.1 官方包 sha256 OK、全仓
  detect --no-git + baseline 真跑只剩本地 .tmp 垃圾
  1 处（未跟踪、CI 无此文件），新规则 8 处假夹具
  精确值 allowlist 登记；trivy 本地 DB 150MB 超配额
  装不下，真跑以 CI runner 终态为准不冒充；
  tests/test_security_gate.py 24 passed（含新钉版
  一致守卫）。
- 五条件：真装✓（官方包/镜像 digest 钉死）真跑△
  （gitleaks 本地全仓真跑✓、trivy 待 CI）入口✓
  （CI 硬门 + pre-commit 本地门）配套✓（守卫测试
  同批）CI 对应 SHA 待推公开终态。未齐不销账。
- QG 独立验收：不销账，P1 配套漏同步（cluster51 守卫
  旧 trivy 钉红、NOTICE/registry 旧 gitleaks 版、trivy
  零登记）已修：三面同升新钉 + trivy 补登记 + 守卫
  扩计数与配套面，29 passed。P2 存量（allowlist 宽
  regex/fixtures 路径豁免、baseline 行指纹）登记未动，
  非本面引入。销账还差对应 SHA CI 终态绿（含 trivy
  步；恢复分支 push 不自触发 ci.yml，待 ci-watch
  dispatch 终态）。


## 面11 语音 sherpa-onnx 整套官方 + FunASR 预置（2026-12-31）
- 实查：sherpa-onnx 2.0.4（Apache-2.0）已是运行期依赖整套
  官方用法——唤醒 KeywordSpotter、VAD VoiceActivityDetector
  (Silero)、声纹 SpeakerEmbeddingExtractor、分离
  OfflineSpeakerDiarization，pyproject/requirements hash/
  uv.lock/NOTICE/SBOM 在册。FunASR 1.5.0（MIT）76 依赖与
  锁集冲突、装入即第二 STT 权威，保持钉版 dev 预置
  status-only（funasr-check 入口、绝不 import），
  faster-whisper 唯一 shipped STT。删自研 0 行如实报：
  RMS VAD 是明确标注的无模型回落、cosine 是 numpy 单一
  权威，均非第二引擎实现；本面是整套真装真跑核销+配套
  补齐，不是新替换。
- 本批：scripts/sherpa_voice_poc.py 官方
  SpeakerEmbeddingManager add/search/verify + 官方配置类
  真跑（CI runner hash 钉装
  packaging/ci-sherpa-poc-requirements.txt，tools-verify
  步在 echarts 前）；oss-registry sherpa 过期 2.0.1 两处
  同升 2.0.4；守卫 tests/test_sherpa_funasr_face11.py。
- 证据：新守卫 4 + funasr status/无原生导入存量 3 =
  7 passed（--noconftest）；ruff 新文件干净；workflow
  yaml 解析 ok。本机未装 sherpa（配额），POC 真跑以
  tools-verify CI 终态为准不冒充。
- 五条件：真装✓（锁/hash/SBOM/NOTICE 齐）真跑△
  （CI POC 终态待验）入口✓（funasr-check/sherpa status
  +语音设置面）配套✓ CI 对应 SHA 待推公开终态。
  未齐不销账。FunASR 真 ASR 仍 NOT_VERIFIED（需
  Hughes 批准自有/授权音频+隔离环境）。
- 还剩：298 队列赢家63/不重复103/落选110/受限22；
  大自研面余向量余面等逐面换。
- QG 独立验收：有条件通过不销账，无 P0；P1 CI 终态
  pending+POC 无模型推理（只证 manager+配置构造，
  四引擎真跑音频未证）；P2 NOTICE 本体行/registry
  version-used-action 已修、守卫加查本体行；P3 文档
  两处/计数口径已改。销账还差 CI 对应 SHA 终态绿+
  带模型真推理或明确降格口径。


## 面12 向量余面 qdrant 整套官方核销（2026-12-31）
- 实查：qdrant-client 1.20.0（Apache-2.0）已是运行期依赖，
  pyproject/requirements hash/uv.lock/NOTICE/SBOM 在册；mem0
  可选向量后端默认 qdrant，Docker infra 官方 server 镜像
  持久化已真验。知识向量索引按 B-12 定版唯一后端本地
  SQLite，显式 JARVIS_VECTOR_BACKEND=qdrant fail-closed，
  本面不冒充知识索引已换 qdrant、不建第二权威。
- 本批：scripts/qdrant_vector_poc.py 官方嵌入式整套用法
  QdrantClient(path=) create_collection/upsert/query_points
  must space_id payload 过滤/delete/关后重开持久化（CI
  runner hash 钉装 packaging/ci-qdrant-poc-requirements.txt
  17 包闭包，tools-verify 步在 echarts 前）；qdrant_status
  单出口 + qdrant-check 前端入口（只查状态不连接）；
  守卫 tests/test_qdrant_face12.py。
- 删自研：vector_value judged_payload_filter +
  payload_filter_may_search 判定整块删 60 行（零生产调用方，
  仅守卫测引用，同步更新 a16/a10 守卫、旧 qdrant audit
  守卫换面12守卫）；payload 过滤真相归官方 Filter/
  FieldCondition，POC 真跑证跨 Space 不漏。
- 五条件：真装△（锁/hash/SBOM/NOTICE 登记齐，pyproject
  仅 >=1.9.0、本机未装、未随包）真跑✓（CI POC 步 success，
  见下）入口✓（qdrant-check）配套△（oss-registry 行本批
  更新，SBOM/NOTICE 在册）CI 对应 SHA 整 run 未绿。未齐
  不销账。
- CI 终态核销（接管线复核）：tools-verify run 53100833227
  @9a414a62b、53101836011 @f8d409a28、53102179392
  @4d1e97a2f 三轮 qdrant whole-package embedded vector POC
  步均 success（hash 钉装整套官方嵌入式用法真跑 PASS，
  跨 Space payload 过滤不漏）；整 run failure 分别因
  echarts face6 步 / MCP face 步（他面欠账，非本面）。
  本面真跑条件关闭；真装△（未随包）+配套△+整 run 绿
  未齐，仍不销账。
- QG 独立验收：不销账，无 P0/P1；P2 五条件真装/配套过满
  已降格△+registry 行更新，P3 审计文档 superseded 注记+
  POC wait=True 已修。
- 还剩：298 队列赢家63/不重复103/落选110/受限22
  （补扫扩账以最新台账为准）；大自研面逐面换续。

## 配套线 面4-10 SBOM 登记补齐（2026-12-31）
- 欠账：面4 chrome-devtools-mcp、面5 promptfoo、面6
  echarts/zrender/tslib、面7 scrapling、面8 dbos/psycopg、
  面10 gitleaks/trivy、biome 共 11 件不在 SBOM（npm 预置/
  可选 extra/CI 门禁二进制，cyclonedx-py requirements 模式
  看不见），五条件配套△。
- 补齐：scripts/generate_sbom.py 新增 OSS_FACE_COMPONENTS
  确定性表（既有 frontend/dev-gate/trimmed 同模式，官方
  CycloneDX 工具链生成），scope 如实标 excluded=预置/门禁
  不随包、optional=可选 extra、无=前端依赖；biome 双许可
  用 CycloneDX expression。verify 逐项与 oss-registry.yaml
  各自 category 版本+许可证交叉核对，漂移即红。
- 登记缺口同批修：zrender/psycopg 新登记，dbos 补
  version 3.9.0，biome version preset 改实钉 2.6.12。
  tslib 锁内双版本（顶层 2.9.1、echarts/zrender 嵌套
  2.3.0）SBOM 登记顶层并在描述明示嵌套版。
- 证据：SBOM 再生 1221→1232 组件纯新增，generate
  --check 字节一致、--verify-only rc0；新守卫
  tests/test_sbom_oss_face_components.py 4 passed +
  e26 派生计数同批更新。面4-10 配套 SBOM 项关闭，
  各面其余欠项（CI 终态/入口跑套件/打包包含）不变，
  仍不销账待 QG 验收 + CI 对应 SHA 绿。
- CI 终态：tools-verify run 53100833227 @9a414a62b
  sherpa 步 success（hash 钉装 2.0.4+POC manager
  add/search/verify 真跑 PASS；两轮 API 名根因
  contains/all_speaker_names 不存在，2.0.4 官方名
  all_speakers，已修）；整 run failure 因 echarts
  face6 步（已知欠账，非本面）。五条件更新：真装✓
  真跑△（manager 真跑✓、四引擎模型推理未证）
  入口✓配套✓CI△（本面步绿、整 run 红 echarts）。
  仍不销账。

## 面 MCP 官方 SDK（2026-12-31，不销账待 CI 终态）
- 实查：协议/会话/工具发现已 FastMCP 4.1.2（Apache-2.0）+
  官方 mcp SDK 2.3.0（MIT）整套，2026-12-19 已删第二套
  注册表/单例/健康检查/手写缓存；本面自研删除 0 行如实报，
  无手写 JSON-RPC 第二权威（gateway/bridge 均走 FastMCP Client）。
- 补官方 SDK 客户端真跑：scripts/mcp_official_sdk_poc.py 用
  mcp.ClientSession+stdio_client 对参考 server 做
  initialize/tools-list/tools-call(calculate=14) 断言；
  packaging/ci-mcp-poc-requirements.txt 哈希闭包 70 包抽自
  uv.lock/requirements.txt；tools-verify 同批加步+路径触发。
  重活 Actions，本机未装未跑（NOT_VERIFIED 本地）。
- 配套：pyproject mcp>=2,<3 + fastmcp-slim[client,server]==4.1.2
  已声明、oss-registry/NOTICE 已登记、前端入口 gateway
  /v1/mcp/* 已在。五条件：真装✓ 真跑△(待CI) 入口✓ 配套✓ CI△。
- CI 终态：tools-verify run 53103300168 MCP 步 success
  （官方 SDK initialize/tools-list 3 工具/calculate=14 PASS）；
  整 run failure 仅 echarts face6 已知欠账。五条件：真装✓
  真跑✓ 入口✓ 配套✓ CI△（本面步绿、整 run 红 echarts）。
  仍不销账待 QG + 整绿。

## Presidio 面（2026-12-31 夜）
- 换：知识面 PII 检测 → Presidio analyzer+anonymizer 2.2.366 整套
  官方用法（MIT），单出口 src/common/presidio_pii.py，官方
  PatternRecognizer 配置中文实体，spaCy en_core_web_sm NER。
- 删：src/knowledge/pii.py 手写正则检测核（442→约200行壳，
  正则/_collect/_detect_* 全删）；未装 extra 时回落 redaction
  唯一权威（密钥面 Presidio 不覆盖，不双写）。
- 配套：[presidio] extra 钉版、哈希 POC 锁、tools-verify 整套
  真跑步、NOTICE、守卫测试、/redaction/pii 前端状态入口。
- 五条件：真装/真跑待 Actions 终态；不销账。剩余：CI 对应 SHA
  绿、SBOM 登记、QG 独立验收、模型分发口径。

## garak 红队评测面（2026-12-31 夜，reliability-12ed92c1ca80）
- 实查：NVIDIA garak 0.18.0（Apache-2.0）已 dev extra 钉版 +
  oss-registry 登记（shipped:false）+ src/common/garak_status.py
  状态面（不 import garak）；缺真跑证据（G audit NOT_VERIFIED）。
- 补真跑：专用 .github/workflows/garak-verify.yml（重活不挤
  tools-verify），packaging/ci-garak-poc-requirements.txt 哈希闭包
  197 包抽自 uv.lock（linux/x86_64/py312 marker），Actions
  --require-hashes 整套装；scripts/garak_redteam_poc.py 官方用法：
  --list_probes + test.Blank/test.Blank/always.Pass 官方测试扫描 +
  encoding.* 真探针（推荐 detector）对 test.Repeat 回声生成器，
  报告 attempt/eval 计数断言。无模型下载、无 Key、无外部目标；
  本机未装未跑。
- 配套：pyproject dev 钉版、oss-registry、状态面、守卫测试
  tests/test_garak_actions_face.py 同批；NOTICE 未登记因 dev-only
  不随包（registry shipped:false 为据）。
- 五条件：真装/真跑待 Actions 终态；不销账待 QG。
- CI 终态：tools-verify run 53104481043 @40bff8dde，Presidio 步
  success（整套安装+analyzer/anonymizer 真跑过），整 run 红在
  echarts face6 步（既有欠账，非本面）；五条件未齐，不销账。

## python-tuf 面（2026-12-31 夜，不销账）
- 换：安全更新元数据 → python-tuf 7.0.1（MIT OR Apache-2.0）
  整套官方用法，单出口 src/upgrade/tuf_client.py 只调官方
  ngclient.Updater（bootstrap root→refresh 四角色验签/过期/
  防回滚→get_targetinfo→download_target 哈希校验），
  本面零自研校验逻辑；securesystemslib[crypto] 官方签名后端。
- 删：0 行如实报。既有签名清单通道（manifest_trust 202 行 +
  downloader 签名校验）仍是现行发布通道；TUF 仓库与 root
  密钥托管未落地前删旧面会断自动更新，待仓库/密钥/发布流水线
  齐后整体接管再删，不双权威并行宣称。
- 真跑：scripts/tuf_update_poc.py 官方 Metadata API 建四角色仓
  + localhost 服务，正常 target 下载一致、篡改 target 被拒、
  过期 timestamp 被拒，三断言 PASS（本机隔离 venv 实测，
  Actions 同步整套哈希装真跑）。
- 配套：[tuf] extra 钉版、哈希 POC 锁、tools-verify 步（排在
  echarts 已知红步前）、NOTICE、oss-registry、SBOM 1232→1234、
  守卫测试、前端入口 /v1/upgrade/status 的 tuf 状态字段。
- 五条件：真装✓（extra+哈希锁）真跑✓（POC 三断言，CI 终态欠）
  入口△（仅 status 字段，无生产调用方）配套✓ CI△。剩余：TUF 仓库/root 密钥
  托管（Hughes Key 决策）、发布流水线产 TUF 元数据、旧面删除、
  CI 对应 SHA 绿、QG 独立验收。不销账。

## 沙箱面（2026-12-31 夜，不销账）
- 选一：OpenSandbox 1.3.2（Apache-2.0，AAIF，18.7k星）胜 NVIDIA
  OpenShell（Apache-2.0 但 v0.1.x 实验版、Landlock 内核门槛、
  agent 进沙箱网关形态与 Jarvis 主机形态冲突）。整套官方：
  opensandbox-server（Docker 本地/K8s 后续）+ Python SDK，
  生命周期/命令/文件/egress/credential vault 全归上游。
- 删：0 行如实报。仓内无自研沙箱运行时；sandbox_policy/
  skill_sandbox/selfmod 是 Jarvis 审批壳（Space/审批层保留），
  e2b 是云沙箱另一面（Hughes Key 待批）。单出口
  src/common/opensandbox_runtime.py，fail-closed。
- 真跑：SDK 本机隔离装 1.3.2 实测 API（SandboxSync.create/
  commands.run/destroy）；Docker 整套真跑 scripts/
  opensandbox_poc.py 上 Actions（官方 quickstart：server
  init-config docker→alpine 建沙箱→run/files→destroy 三断言），
  本机 1.5 核不跑 Docker，CI 终态欠。
- 配套：[sandbox] extra 钉版、tools-verify 步+路径、NOTICE、
  oss-registry、SBOM、守卫测试、前端入口 text-tools
  sandbox-check 的 opensandbox 状态字段。
- 五条件：真装△（extra 钉版，默认包未装）真跑△（SDK 实测，
  Docker POC 待 Actions 终态）入口△（status 字段，无生产
  调用方）配套✓ CI△。剩余：Actions POC 绿、生产调用方接
  审批流、server 部署形态（Hughes 宿主决策）、QG 独立验收。
  不销账。
- QG P2 修复：POC 安装哈希钉装（packaging/
  ci-opensandbox-poc-requirements.txt，66 包闭包 --require-hashes；
  server 需 protobuf>=7.35.1 与产品锁 6.33.6 冲突，POC 隔离环境
  不进产品环境）；run_command 出口强制审批（approved=True 才
  执行）+镜像白名单（OPEN_SANDBOX_ALLOWED_IMAGES，默认 alpine）
  +有界超时（默认 60s、上限 300s，超时销毁沙箱）；status 不再
  回域名。CI 对应 SHA 绿与 QG 复验仍欠，不销账。
- CI 终态：garak-verify run 53107144980 success（SHA 325837f80）：
  197 包哈希闭包整套装绿、--list_probes 269 行/225 探针类、
  test.Blank/always.Pass PASS 1/1、encoding.InjectBase64 对
  test.Repeat DecodeApprox+DecodeMatch 均 PASS 256/256、报告
  attempt=514 eval=3。前两轮红根因：探针列表 ANSI 码/格式解析
  （装与测试扫描当时已绿），已修。五条件：真装✓ 真跑✓ 入口✓
  （garak_status 状态面）配套✓ CI✓（本 workflow 绿；整仓 CI
  终态另计）。不销账待 QG 独立验收；真模型目标扫描仍
  NOT_VERIFIED（无 Key/模型，本面只证官方整套真跑）。

## Langflow 面（2027-01-01 夜）
- 评估：langflow-ai/langflow 1.14.1 整套官方用法（MIT），
  `langflow run` 服务+/health_check+/api/v1/version+登录鉴权，
  Actions 整装真跑 scripts/langflow_poc.py（预检 15 项在脚本头）。
- 删自研：0 行（如实）。Langflow 自带第二工作流权威，
  464 包传递依赖（哈希锁实测），与 engine-store 唯一权威
  冲突；权威裁定（外部服务集成 vs 替换自研工作流面）前
  不接线、不进运行期依赖，仅 [langflow] extra 钉版+
  状态单出口 src/common/langflow_status.py+NOTICE 登记。
- 五条件：真装△（Actions 哈希整装待终态）真跑△（同左）
  入口△（status 字段，无生产调用方）配套✓ CI△。
  剩余：Actions POC 绿、权威裁定、前端真入口、QG 独立验收。
  不销账。

- CI 终态：tools-verify run 53116331354 failure，红在
  gitleaks/syft/grype 步：Langflow 整套传递 orjson 3.13.0
  Critical CVE-2026-120506/GHSA-x24x-6cph-g679 无修复版
  （langflow-base 同样带），Langflow POC 步被跳过未真跑。
  处置：撤哈希锁+extra 钉装+workflow 步（不降 grype 门、
  不排除扫描），状态出口登记阻断；上游 orjson 修复或
  Langflow 去 orjson 后重跑整套。五条件真装✗真跑✗，不销账。

## TTS 面 VoxCPM/CosyVoice 选一（2027-01-01 夜）
- 选一：VoxCPM 2.0.3 胜出（OpenBMB，Apache-2.0 代码+权重，
  PyPI 整套官方包，from_pretrained+generate+soundfile 官方
  用法，声音克隆/设计面 Kokoro 无）。CosyVoice 落选：
  Apache-2.0 但无 PyPI 包，官方装法 clone+子模块+conda
  Python 3.10，与 Jarvis Python 3.12 打包冲突，模型下载
  约 9.8GB；不装第二套克隆式 TTS。
- 重活预检：torch>=2.5,<2.16（2.16 删 torch.jit.script 致
  voxcpm import 崩，上游 issue 496），CPU wheel 索引避
  CUDA 多 GB 载荷，最小官方权重 VoxCPM-0.5B，
  load_denoiser=False 免额外模型；专用 tts-verify workflow
  （60 分钟超时）整装真跑 scripts/voxcpm_tts_poc.py，
  断言采样率/时长/有限样本/非静音 RMS。本机 1.5 核不装不跑。
- 删自研：0 行（如实）。shipped TTS 权威仍 Kokoro-82M
  ONNX（src/voice/tts.py）；VoxCPM 接线（克隆/设计面 vs
  替换 Kokoro）须权威裁定，未裁定不进运行期依赖，仅
  [voxcpm] extra 钉版+状态单出口+NOTICE 登记。
- 五条件：真装△（Actions 整装待终态）真跑△（同左）
  入口△（status 字段，无生产调用方）配套✓ CI△。
  剩余：tts-verify 终态、权威裁定、前端真入口、QG 独立
  验收。不销账。
- CI 终态：tts-verify run 53119717567 success（首轮
  53119233974 红：voxcpm 传递 CUDA torchaudio 缺
  libcudart.so.13，已 CPU wheel 对齐修复不降门）。
  voxcpm=2.0.3 torch=2.15.0+cpu，0.5B 权重加载 15.8s，
  PASS sr=16000 duration=1.12s rms=0.1014 synth=4.0s。
  五条件更新：真装✓ 真跑✓ 入口△ 配套✓ CI△（本
  workflow 绿，整仓 CI 终态另计）。不销账待权威裁定+
  前端真入口+QG 独立验收。

## 图像面 InvokeAI/ComfyUI 选一（2027-01-01 夜）
- 选一：InvokeAI 7.0.1 胜出（invoke-ai/InvokeAI，Apache-2.0
  应用代码，PyPI 整套官方包，Python 3.12 only，官方手动装法
  uv venv + uv pip install --torch-backend + invokeai-web
  --root，UI/API 127.0.0.1:9090）。ComfyUI 落选：GPL-3.0
  受限，只学设计不拿代码，维持 comfyui_status 状态单出口。
- 重活预检：torch CPU backend 避 CUDA 多 GB 载荷，新空 root
  （v7 数据库单向迁移不复用 v6 root），不下模型权重
  （GB 级、各模型许可证不同：SD OpenRAIL、FLUX.1 schnell
  Apache-2.0、dev 非商用、PiD 权重非商用排除）；专用
  image-verify workflow（60 分钟超时）整装真跑
  scripts/invokeai_poc.py，断言服务起 + /docs 200。真生成
  须 GPU（SD1.5 最低 4GB VRAM）+ 模型，NOT_VERIFIED。
  本机 1.5 核不装不跑。
- 删自研：0 行（如实）。shipped 图像权威仍
  Pollinations + PIL procedural（src/media/providers.py）；
  InvokeAI 自带第二图像权威（服务/DB/模型仓），接线须
  权威裁定，未裁定不进运行期依赖，仅 [invokeai] extra
  钉版 + 状态单出口 src/common/invokeai_status.py +
  NOTICE 登记。
- 五条件：真装△（Actions 整装待终态）真跑△（同左，
  生成 NOT_VERIFIED）入口△（status 字段，无生产调用方）
  配套✓ CI△。剩余：image-verify 终态、权威裁定、前端
  真入口、QG 独立验收。不销账。
- CI 终态：image-verify run 53120750306 success（首轮即绿，
  uv 整装 invokeai==7.0.1 --torch-backend=cpu，
  invokeai-web 起服务 root HTTP 200、/docs HTTP 200，
  PASS；真生成 NOT_VERIFIED 无 GPU/模型）。五条件更新：
  真装✓ 真跑✓（服务面）入口△ 配套✓ CI△（本 workflow
  绿，整仓 CI 终态另计）。不销账待权威裁定 + 前端真入口
  + QG 独立验收。

## 自动化面 Activepieces CE / n8n 选一（2027-01-01 夜）
- 选一：Activepieces CE 0.95.0 胜出（activepieces/activepieces，
  MIT core，ee 目录商业许可永不启用，官方整套 Docker 镜像
  ghcr.io/activepieces/activepieces:0.95.0 钉版不用 latest——
  上游 latest 标签 2026 年曾数月停滞）。n8n 落选：Sustainable
  Use License 受限，只学设计不拿代码（补扫台账已定替代）。
- 现状实查：shipped 仅 @activepieces/piece-http 0.13.8 经
  connect_apps 执行（src/integrations/activepieces，SBOM/
  NOTICE/锁齐），平台整套未装；工作流权威 src/workflow。
- 重活预检：官方单容器 hobbyist 路线 AP_DB_TYPE=PGLITE +
  AP_REDIS_TYPE=MEMORY + AP_EDITION=ce（官方一键安装器写
  AP_EDITION=ee 故不用）+ AP_TELEMETRY_ENABLED=false +
  SANDBOX_CODE_ONLY，密钥 runner 内现生成不入仓；生产路线
  官方 Compose app+worker+Postgres pgvector+Redis
  （>=2 vCPU/4GB）NOT_VERIFIED。专用 automation-verify
  workflow（30 分钟超时）整装真跑 scripts/activepieces_poc.py，
  断言 /api/v1/health 200 + 前端 root 200；flow 创建/执行
  NOT_VERIFIED。本机 1.5 核不装不跑（GB 级镜像）。
- 删自研：0 行（如实）。CE 平台是第二工作流/自动化权威
  （自带服务/DB/队列），接线须权威裁定（与 src/workflow、
  piece-http 执行面如何分工），未裁定不进运行期，仅状态
  单出口 src/common/activepieces_platform_status.py +
  NOTICE/SBOM 登记。
- 五条件：真装△（Actions 整装待终态）真跑△（同左，flow
  执行 NOT_VERIFIED）入口△（status 字段，无生产调用方）
  配套✓ CI△。剩余：automation-verify 终态、权威裁定、
  前端真入口、QG 独立验收。不销账。
- CI 终态：automation-verify run 53124677633 success（首轮
  即绿，1m8s，官方镜像整拉 + 单容器 POC health
  {"status":"Healthy"}、root HTTP 200，PASS；flow 执行与
  Compose 生产路线 NOT_VERIFIED）。五条件更新：真装✓
  真跑✓（平台服务面）入口△ 配套✓ CI△（本 workflow 绿，
  整仓 CI 终态另计）。不销账待权威裁定 + 前端真入口 +
  QG 独立验收。

## 微调面 LLaMA-Factory / Unsloth 选一（2027-01-01 夜）
- 选一：LLaMA-Factory 0.9.5 胜出（hiyouga/LlamaFactory，
  Apache-2.0 全仓含 LlamaBoard WebUI，PyPI 整套官方包，
  Python >=3.11）。Unsloth 落选：双许可证，核心 Apache-2.0
  但 Studio/CLI 部分 AGPL-3.0、unsloth-zoo LGPL/AGPL 混杂，
  受限只学设计不拿代码（补扫台账已定替代 unsloth→
  llamafactory）。
- 现状实查：shipped 微调面 src/ai/distill_finetune.py 只有
  治理层（通道登记、50 美元成本上限、作业台账），真通道
  一律拒绝提交、仅 stub，无真训练；付费蒸馏二期 Hughes
  已停放。llamafactory/unsloth 均未装未声明。
- 重活预检：torch CPU backend 避 CUDA 多 GB 载荷，tiny
  random Llama 模型（MB 级）+ 8 行 alpaca 数据 CPU LoRA
  真训 2 步证官方训练环（数据集登记/模板/adapter 落盘）；
  真微调须 GPU + 模型权重（各有许可证），NOT_VERIFIED。
  LlamaBoard 默认宽绑定无登录，POC 不起 WebUI，将来用须
  钉 127.0.0.1。专用 finetune-verify workflow（60 分钟
  超时）整装真跑 scripts/llamafactory_poc.py。本机 1.5 核
  不装不跑。
- 删自研：0 行（如实）。LLaMA-Factory 是第二训练权威
  （自带 CLI/WebUI/数据集登记），接线须权威裁定（与
  distill_finetune 治理层如何分工、付费蒸馏是否重启），
  未裁定不进运行期依赖，仅 [llamafactory] extra 钉版 +
  状态单出口 src/common/llamafactory_status.py + NOTICE
  登记。
- 五条件：真装△（Actions 整装待终态）真跑△（同左，真
  GPU 微调 NOT_VERIFIED）入口△（status 字段，无生产
  调用方）配套✓ CI△。剩余：finetune-verify 终态、权威
  裁定、前端真入口、QG 独立验收。不销账。
- CI 终态：finetune-verify run 53125139630 success（首轮
  即绿，36s，uv 整装 llamafactory==0.9.5 --torch-backend=
  cpu，llamafactory-cli train tiny random Llama CPU LoRA
  2 步 train_loss 10.3、adapter_model.safetensors 落盘，
  PASS；真 GPU 微调 NOT_VERIFIED）。五条件更新：真装✓
  真跑✓（训练环面）入口△ 配套△（QG 实核：NOTICE/守卫
  齐，uv.lock/SBOM 未同步 extra 钉版）CI△（本 workflow
  绿，整仓 CI 终态另计）。QG 独立验收无 P0、不销账。
  剩余：权威裁定、前端真入口、lock/SBOM 配套补齐。

## Pi 编码 harness 面（2027-01-01 夜）
- 选一：Pi 1.11.0 胜出（earendil-works/pi，MIT 整仓：
  pi-ai 统一 LLM API + pi-agent-core agent loop +
  pi-coding-agent CLI + pi-tui，npm
  @earendil-works/pi-coding-agent 钉版，Node >=22.19，
  官方装法 npm install -g --ignore-scripts）。cline/aider/
  gemini-cli 重复落选只学设计（补扫台账 1 类候选 pi 已定，
  余重复）。旧 @mariozechner 作用域 0.73.1 已弃用不用。
- 现状实查：shipped agent 权威 Jarvis orchestration/
  agent_runtime（Space 隔离+审批门）；Pi 仅 openclaw
  vendored NOTICE 提及，未装未声明、无生产调用方。
- 重活预检：npm 整套约 171MB node_modules，本机 1.5 核
  不装不跑；专用 pi-verify workflow（Node 24.24.0 钉版，
  30 分钟超时）整装真跑 scripts/pi_harness_poc.py：
  --version 钉版 + --help 模式面 + RPC JSONL
  get_state（get_commands 已发送未断言，QG P2；隔离 HOME、--no-session、
  PI_SKIP_VERSION_CHECK=1）。无 live key：model prompt 与
  工具执行 NOT_VERIFIED。
- 删自研：0 行（如实）。Pi 是第二 agent-loop 权威且上游
  故意不做权限弹窗，bash/edit/write 裸接会绕 Jarvis 审批；
  接线须权威裁定（RPC 置于审批+Space 沙箱之后），未裁定
  不进运行期，仅状态单出口 src/common/pi_harness_status.py
  + NOTICE/oss-registry/SBOM 登记。
- 五条件：真装△（Actions 整装待终态）真跑△（同左，
  prompt NOT_VERIFIED）入口△（status 字段，无生产调用方）
  配套✓ CI△。剩余：pi-verify 终态、权威裁定、前端真入口、
  QG 独立验收。不销账。
- CI 终态：pi-verify run 53125563038 success（首轮即绿，
  npm 整装 @earendil-works/pi-coding-agent@1.11.0
  --ignore-scripts added 121 packages，pi --version 1.11.0、
  --help 模式面、RPC get_state success messageCount=0，
  PASS；model prompt 与工具执行 NOT_VERIFIED 无 live key）。
  五条件更新：真装✓ 真跑✓（CLI/RPC 面）入口△ 配套✓
  CI△（本 workflow 绿，整仓 CI 终态另计）。不销账待权威
  裁定 + 前端真入口 + QG 独立验收。
- QG 独立验收：无 P0/P1、不销账。P2 get_commands 未断言
  已降格表述 + rpc 退出码补断言；P3 NOTICE 版权行改
  Earendil Inc.、SBOM 仅顶层登记（121 传递依赖未枚举，
  excluded 未打包）、status PATH 探针不验版本。剩余：
  权威裁定、前端真入口、live key prompt/工具执行验证。

## 飞书官方 CLI 面（2027-01-01 夜）
- 选一：larksuite/cli 官方整套胜出（MIT，npm
  @larksuite/cli 钉版 1.0.102，Node >=16，postinstall 拉
  官方 Go 二进制；200+ 命令覆盖消息/文档/多维表格/日历/
  邮件/任务/会议 + 原始 Open Platform api + 官方 Agent
  Skills）。无第二飞书工具权威；自研飞书适配代码不存在。
- 现状实查：shipped 面仅 chat_adapters 登记条目（feishu，
  Lark OpenAPI SDK 标签 + JARVIS_FEISHU_APP_SECRET），无生产
  调用方、无真账号。注意 lark 1.3.1 是 EBNF 语法库，与飞书
  无关，不混淆。
- 重活预检：npm 包本体约 151KB 但 postinstall 下载官方
  二进制，本机 1.5 核不装不跑；专用 feishu-cli-verify
  workflow（Node 24.24.0 钉版，15 分钟超时）整装真跑
  scripts/feishu_cli_poc.py：--version 钉版 + --help 命令面
  + 无账号 auth status 必须 fail-closed（隔离 HOME、清
  FEISHU/LARK 环境）。无真账号：真发真读 NOT_VERIFIED，
  不假绿。
- 删自研：0 行（如实）。上游自警 CLI 以授权用户身份行事、
  有提示注入/数据泄漏风险；接线须 Hughes 亲连账号 +
  Jarvis 审批门 + Space 隔离，未连不进运行期，仅状态单
  出口 src/common/feishu_cli_status.py + NOTICE/
  oss-registry/SBOM 登记。
- 五条件：真装△（Actions 整装待终态）真跑△（同左，真
  账号 NOT_VERIFIED）入口△（status 字段，无生产调用方）
  配套✓ CI△。剩余：feishu-cli-verify 终态、Hughes 连
  账号裁定、前端真入口、QG 独立验收。不销账。
- CI 终态：feishu-cli-verify run 53126033052 success
  （首轮即绿，npm 整装 @larksuite/cli@1.0.102 added 7
  packages，lark-cli version 1.0.102、--help 3664 字节、
  无账号 auth status rc=3 fail-closed，PASS；真账号真发
  真读 NOT_VERIFIED）。五条件更新：真装✓ 真跑✓（CLI 面）
  入口△ 配套✓ CI△（本 workflow 绿，整仓 CI 终态另计）。
  不销账待 Hughes 连账号裁定 + 前端真入口 + QG 独立验收。
- QG 独立验收：无 P0/P1、不销账。P2：SBOM 仅顶层登记
  （npm 实装 7 包 6 传递依赖未枚举，excluded 未打包）、
  status PATH 探针不验钉版、chat_adapters 旧 feishu 条目
  与 CLI 胜者关系待裁（无生产调用方，非第二运行权威，
  Hughes 连账号时一并裁清保留哪面）。P3 POC 断言偏弱
  （auth 子串放行、help 只查两词），下批加强。剩余：
  Hughes 连账号裁定、前端真入口、真账号验证。

## Discord/Slack/Telegram 官方渠道面（2027-01-01 夜）
- 选一（Python 整套官方用法）：Discord 用 discord.py 2.7.1
  （MIT，胜 discord.js 的 JS 第二运行时）；Slack 用官方
  slack_sdk 3.53.0（MIT，含 SignatureVerifier/WebClient/
  Block Kit，胜 Bolt JS）；Telegram 用 aiogram 3.34.0
  （MIT，胜 python-telegram-bot LGPL-3.0-only 受限与
  grammY 的 JS 运行时）。可选 [channels] extra 精确钉版。
- 现状实查：shipped 权威仍 src/ai/channels.py（Telegram
  webhook/发送/白名单/审批 1624 行）+ chat_adapters 登记
  标签（grammY/Bolt/discord.js 旧标签与 Python 胜者关系
  待权威裁定，无第二运行权威）；Discord/Slack 无自研
  适配代码。无真账号、无 bot token。
- 重活预检：三 SDK 整装只在 chat-channels-verify Actions
  （Python 3.12，15 分钟超时）真跑
  scripts/chat_channels_poc.py：钉版核对 + discord
  intents/embed/命令树 + slack 官方签名验签与篡改拒绝 +
  aiogram Update 解析/键盘序列化，全离线无真账号调用。
  真发真读 NOT_VERIFIED，不假绿。
- 删自研：0 行（如实）。接线须 Hughes 亲连自己的 bot +
  Jarvis 审批门 + Space 隔离 + 与 shipped 发送面权威裁定，
  未连不进运行期，仅状态单出口
  src/common/chat_channels_status.py + NOTICE/
  oss-registry/SBOM 登记。
- 五条件：真装△（Actions 整装待终态）真跑△（同左，真
  账号 NOT_VERIFIED）入口△（status 字段，无生产调用方）
  配套✓ CI△。剩余：chat-channels-verify 终态、Hughes
  连 bot 裁定、前端真入口、QG 独立验收。不销账。

## OTel Collector 管道面（2027-01-01 夜，督工顶替）
- 选面：714 台账补扫 1 类赢家 otel-collector（OTel 管道
  整面缺失，面 9 只给了 SDK 半边 tracing.py env 门导出，
  接收管道从未给）。依赖就绪、Hughes 真用得上（链路追踪
  导出管道）；已做面（TTS/InvokeAI/Langflow 阻断/
  Activepieces/LLaMA-Factory/Pi/飞书 CLI/三渠道）不重复；
  与 ci-watch 写路径无冲突。
- 换哪家：otel/opentelemetry-collector-contrib:0.167.0
  整套官方镜像钉版（Apache-2.0，CNCF OpenTelemetry，
  2027-01-01 web 实查许可证+版本；core 版缺 health_check/
  debug 组件，contrib 为官方全集）。删自研 0 行如实报：
  shipped 追踪权威仍 src/observability/tracing.py，
  collector 未接为导出端点。
- 配套同批：status 单出口 otel_collector_status、Actions
  POC（health 200 + OTLP/HTTP 真发 span + debug exporter
  日志见 span 名）、workflow paths 含 NOTICE/registry/
  SBOM/文档、registry+NOTICE+SBOM 登记、守卫测试。
  镜像钉版无 Python 依赖，uv.lock 不动如实报（不重蹈
  三渠道 lock 缺件：本面无 lock 件可缺）。
- 诚实边界：本批不推公开（推公开拦停等 Hughes 平话
  放行），workflow 未跑，NOTICE/status 不提前写 proven
  （吸取三渠道 QG P2）；Actions 终态、生产接线（端点/
  鉴权/保留期/日志信号隐私）、前端入口均欠账
  NOT_VERIFIED。不销账。

## CI 红簇1+2 锁冲突/trivy CVE（2027-01-01）
- 簇1 Presidio lock 冲突根因：presidio-analyzer 2.2.366 要求
  numpy<2.5，核心 numpy>=2.5.5 同环境不可共装；同类冲突
  invokeai（win32/ARM64 numpy<2.4）、llamafactory（av<=16 vs
  核心 av>=18.1）、voxcpm（tomlkit/pillow 传递约束）。四面
  extra 钉版令 uv lock 全局无解（CI Lockfile Freshness 红，
  run 53134058037）。诚实处理：四 extra 空置写明冲突（langflow
  先例），整套钉版只留隔离哈希锁/workflow + Actions 真跑，
  不假装 extra 可装；可解的 tuf/sandbox/channels extra 闭包
  同批进 uv.lock。Presidio 同环境接线待 numpy 面裁定。
- 簇2 trivy HIGH：stanza CVE-2026-54499（修复 1.12.2）、
  transformers CVE-2026-145808（修复 5.25.0）。上游
  argostranslate 1.11.0 精确钉 stanza==1.10.1、garak 0.18.0
  限 transformers<5.20，无可达修复版新上游；tool.uv
  override-dependencies 精确钉最小修复版真修（stanza>=1.15
  传递 orjson 3.13.0 Critical 不取），.trivyignore 零登记
  不变。garak POC 哈希闭包同步 transformers 5.25.0
  （197→199 包），兼容性待 garak-verify Actions 真跑裁定。
- 五条件：本批为 CI 修红配套，不销账任何面。

## github-mcp 面（2027-01-01，SBOM线179/714赢家批次，不销账）
- 换哪面/选谁：GitHub 工具面赢家 github/github-mcp-server
  2.4.2（GitHub 官方，MIT）整套官方 Docker 镜像 digest 钉版；
  此前仅 MCP 预置指向未钉版镜像（隐含 latest）无只读界，
  本批钉版+默认 GITHUB_READ_ONLY=1+令牌 vault-only，
  参数唯一权威 src/common/github_mcp_status.py。
- 删自研 0 行（如实）：无自研 GitHub MCP server 可删。
- 入口：MCP 预置 github（默认停用）+ text-tools
  github-mcp-check 状态入口 Hughes 点得到。
- 配套同批：NOTICE/oss-registry/SBOM（1241→1242）/
  守卫 tests/test_github_mcp_face.py/面台账。
- 真跑：github-mcp-verify run 53168894698 success 首轮绿，
  docker stdio initialize server v2.4.2 + tools/list 28
  工具、只读下写工具 0；真令牌读写 NOT_VERIFIED，
  Hughes 亲连令牌。
- 五条件：真装✓（Actions 镜像）真跑✓（列举面）入口✓
  配套✓ CI△（本 workflow 绿，整仓终态另计）。
  不销账，QG 独立验收欠。

## 身份/密钥面（2027-01-01，SBOM赢家批次2，不销账）
- 身份选一：Keycloak 26.8.4（Apache-2.0 整仓、CNCF、无
  enterprise 目录/付费版）胜 authentik 2026.11.1（MIT core
  但 authentik/enterprise/ 独立许可证、server+worker+PG、
  worker 挂 Docker socket），落选不装只学设计。整套官方
  镜像 quay.io/keycloak/keycloak 精确 tag 钉版，Actions
  start-dev + OIDC discovery POC；生产 start+PG+TLS 待
  Hughes 宿主/权威裁定（Jarvis 无登录墙，第二身份权威）。
- 密钥面：Infisical v0.167.32（MIT Expat，ee/ 企业许可
  永不启用、无 LICENSE_KEY）整套官方镜像 + PostgreSQL +
  Redis（官方 compose 形态），Actions 栈 POC；shipped
  密钥权威仍本地 vault（出站同步必问），接线待裁定。
- 删自研 0 行（如实）：无自研 IdP/密钥服务器可删；
  auth_value/secret_value 判定层保留。
- 入口：text-tools keycloak-check/infisical-check 状态
  入口 Hughes 点得到（只查状态不启动不读账号密钥）。
- 配套同批：NOTICE/oss-registry/SBOM/守卫
  tests/test_identity_secrets_face.py/面台账。
- 真跑：identity-secrets-verify run 53170718969 success
  首轮绿，Keycloak OIDC discovery PASS + Infisical
  /api/status 200 PASS，digest 已回填钉版；
  真 realm 登录、真账号密钥注入 NOT_VERIFIED。
- 五条件：真装✓ 真跑✓（服务面）入口✓ 配套✓ CI△
  （本 workflow 绿，整仓终态另计）。不销账，
  QG 独立验收欠。

## 备份/数据面（2027-01-01，SBOM赢家批次3，不销账）
- 备份选一：restic 0.20.0（BSD-2-Clause 整仓）胜 rclone
  （MIT 落选不装：云同步工具，装即第二同步/备份权威 +
  明文远端凭证，docs/RCLONE-AUDIT-20261229.md，只学
  校验和/bisync 纪律）。restic 此前已胜 Kopia 实测选一、
  适配层 src/backup/restic_engine.py 在位（Jarvis 管清单
  保留、密码 backup.key 种子派生、恢复逐文件哈希对账）；
  整套官方单二进制，归档 sha256 钉
  packaging/restic-manifest.json，随包 runtime-restic/。
  本批补状态单出口 src/common/restic_status.py +
  Actions 官方归档下载验 sha256 后 init/backup/
  snapshots/check/restore 往返 POC。
- 数据面：Polars 2.2.0（MIT 整仓，付费分布式层 Nanook
  独立产品永不拿）整套官方 PyPI 包精确钉版进可选
  dataframe extra（原生轮子大不进默认包，同 duckdb
  分档）；单出口 src/common/polars_status.py，Actions
  lazy filter/group_by + SQL + parquet 往返 POC。
  DuckDB 仍用量账本聚合出口，SQLite 仍唯一真相。
- 删自研 0 行（如实）：age 全量归档与 restic 增量去重
  分工不同保留；无自研数据框引擎可删。
- 入口：text-tools restic-check/polars-check 状态入口
  Hughes 点得到（只查状态不执行不碰仓库/数据）。
- 配套同批：NOTICE/oss-registry（polars 赢家 + rclone
  落选登记）/SBOM/守卫 tests/test_backup_data_face.py/
  面台账。
- 真跑：backup-data-verify run 53176970742 success
  首轮绿，RESTIC_POC PASS（官方归档 sha256
  0ccd9fa7… 与 manifest 钉一致、init/backup/check/
  restore 往返字节对账）+ POLARS_POC PASS 2.2.0
  （lazy agg/SQL/parquet 往返精确断言）；
  真远端仓库/真账号、Windows 随包二进制、真用户
  数据集 NOT_VERIFIED。
- 五条件：真装✓ 真跑✓（POC 面）入口✓ 配套✓ CI△
  （本 workflow 绿，整仓终态另计）。不销账，
  QG 独立验收欠。

## 文档面（2027-01-01，SBOM赢家批次4，不销账）
- 文档选一裁定：714 台账既定分工而非删落选者
  （OSS-UNIQUE-LEDGER 文档解析/OCR 行：docling +
  markitdown 分工）——MarkItDown 0.1.10（MIT，
  Microsoft 整套官方 PyPI 包 pdf/docx/pptx extras）
  唯一文档转 Markdown 权威，单出口
  src/common/markdown_convert.py（字节+显式格式、
  magic 校验、插件关、不抓 URL 不上云、失败返
  None）；docling-slim 2.159.2 + docling-core
  2.110.0（MIT，The Docling Contributors，只装
  slim base，torch/OCR/模型 standard extras 一行
  不拿）唯一 DoclingDocument 校验/渲染权威，单
  出口 src/common/docling_doc.py。两者互不构成
  第二转换权威，删任一即断已交付入口，故不删。
- 删自研 0 行（如实）：无自研文档解析器可删；
  ingest_value/document_value 判定层保留。
- 入口：text-tools doc-to-markdown（MarkItDown）+
  docling-doc（Docling）Hughes 点得到。
- 配套同批：NOTICE/oss-registry/SBOM（三包 purl
  在册）/守卫 tests/test_document_face.py/面台账。
- 真跑：document-verify Actions POC 已备（官方
  PyPI 精确钉版，真生成 docx/pdf/html/csv 经单
  出口转换 + 垃圾字节 fail-closed + DoclingDocument
  校验渲染往返）；终态待回填。真用户文档、全量
  PDF/OCR 管线（standard extras）、xlsx extra
  NOT_VERIFIED。
- 五条件：真装✓ 真跑△（POC 终态待）入口✓
  配套✓ CI△。不销账，QG 独立验收欠。

## 存储/消息面（2027-01-01，SBOM赢家批次5，不销账）
- 许可证先行裁定：minio-py 7.2.20 客户端 SDK
  Apache-2.0（wheel LICENSE 2026-12-30 巡逻9 实读）
  整套官方用法直接用，S3 对象存储唯一权威，单出口
  src/common/minio_endpoint.py；MinIO server
  AGPL-3.0 且上游已归档冻结（社区版仅源码、无安全
  修复），受限永不拿、不随包、不作 CI fixture，
  只学设计。S3 服务端替代走 Apache-2.0 路线
  （SeaweedFS/RustFS/云 S3），生产选型待 Hughes
  宿主裁定。nats-py 2.17.0 客户端与 NATS server
  均 Apache-2.0，客户端唯一权威单出口
  src/common/nats_url.py；Jarvis 消息权威仍
  LocalScheduler + SQLite outbox，不冒充生产接线。
- 删自研 0 行（如实）：无自研 S3 客户端/消息客户端
  可删；endpoint/url 判定层保留。
- 入口：text-tools minio-endpoint-check +
  nats-url-check Hughes 点得到（只校验不连接、
  不回显凭证）。
- 配套同批：NOTICE/oss-registry（AGPL 裁定入册）/
  SBOM（两包 purl 在册，无新 shipped 依赖不 regen）/
  守卫 tests/test_storage_messaging_face.py/面台账/
  哈希闭包 packaging/ci-storage-messaging-poc-
  requirements.txt（uv universal，共享依赖钉 shipped
  版本）。
- 真跑：storage-messaging-verify run 53190483004
  success 首轮绿（38s，SHA 751380aeb）：minio
  bucket/object 全操作 + presigned 对 SeaweedFS
  4.57 Apache-2.0 官方镜像临时 fixture PASS；
  nats-py pub/sub + request/reply + JetStream
  stream/publish/pull/fetch/ack 对 nats:2.15.4-alpine
  官方镜像 -js PASS。镜像 digest 在 run 日志内，
  本机日志拉取遇宿主重启未回填，精确 tag 钉版
  不变。真云 S3 账号/真用户对象、生产 NATS
  集群/TLS/auth、生产 S3 服务端选型 NOT_VERIFIED。
- 五条件：真装✓ 真跑✓（POC 面）入口✓ 配套✓
  CI△（本 workflow 绿，整仓终态另计）。不销账，
  QG 独立验收欠。

## 可观测面（2027-01-01，SBOM赢家批次6，不销账）
- 许可证先行裁定：prometheus-client 0.26.0
  （Apache-2.0 AND BSD-2-Clause）指标存储/暴露
  唯一权威，单出口 src/observability/metrics.py
  （reliability 外壳委托，手写第二套 exposition
  早批已删）；Prometheus server Apache-2.0，
  官方镜像 prom/prometheus:v2.53.3 digest 钉版
  仅作 Actions 临时 fixture，不随包、不作生产
  第二存储/告警权威。langfuse Python SDK 5.4.0
  （MIT，Copyright (c) 2022 Finto Technologies）
  整套官方用法直接用，单出口
  src/common/langfuse_status.py；服务端核心 MIT
  但 ee/、web/src/ee/、worker/src/ee/、
  packages/shared/src/server/ee/ 企业许可证
  受限永不拿、不随包、不作 CI fixture（官方
  服务端镜像含 ee 代码），只学设计。OTel 仍
  唯一追踪权威，不造第二追踪权威。
- 删自研 0 行（如实）：本批无自研指标/tracing
  客户端可删（手写 exposition 早批已删）；
  metrics_value/observability_value 判定层保留。
- 入口：GET /v1/metrics/prometheus（Prometheus
  exposition）+ text-tools langfuse-check
  Hughes 点得到（只查状态不发数据不回显密钥）。
- 配套同批：NOTICE/oss-registry（ee 裁定入册）/
  SBOM（两包 purl 在册，无新 shipped 依赖不
  regen）/守卫 tests/test_observability_face.py/
  面台账/哈希闭包 packaging/ci-observability-
  poc-requirements.txt（uv universal 29 包，
  共享依赖钉 shipped 版本）。
- 真跑：observability-verify run 53218960521
  success（SHA 5d0ddc5b2；首轮 53211176172 红
  根因 TemporaryDirectory 0700 容器 nobody 读
  不到配置，chmod 0755 修绿）：prometheus_client
  四型指标+exposition+promtool check+server
  抓取/PromQL/targets/rules PASS；langfuse SDK
  span/generation/score 经 OTLP protobuf+scores
  REST 本地捕获字节断言 PASS。真 Langfuse
  host+密钥/真用户 trace、生产 Prometheus
  抓取/告警接线 NOT_VERIFIED。
- 五条件：真装✓ 真跑✓（POC 面）入口✓ 配套✓
  CI△（本 workflow 绿，整仓终态另计）。不销账，
  QG 独立验收欠。

## queue面（2027-01-01，SBOM赢家批次7，不销账）
- 许可证先行裁定：pika 1.5.2 BSD-3-Clause（PyPI
  license 字段 2027-01-01 复读，wheel LICENSE
  2026-12-30 巡逻5 实读）AMQP 唯一权威，单出口
  src/common/amqp_url.py；kafka-python 3.0.13
  Apache-2.0（PyPI license_expression 复读，wheel
  LICENSE 巡逻6 实读）Kafka 唯一权威，单出口
  src/common/kafka_bootstrap.py。选一裁定：AMQP 与
  Kafka 不同线协议非重复器官，pika 说不了 Kafka、
  kafka-python 说不了 AMQP，按批次5/6 先例各协议
  一赢家双保留，删任一即删能力；落选为同协议替代
  客户端（aio-pika/confluent-kafka 等）不装登记。
  RabbitMQ server MPL-2.0（文件级 copyleft）只作
  Actions digest 钉版临时 fixture，未修改不随包
  不分发；Apache Kafka server Apache-2.0，官方
  镜像 digest 钉版仅 fixture。Jarvis 队列权威仍
  LocalScheduler + SQLite outbox，不冒充生产接线。
- 删自研 0 行（如实）：无自研 AMQP/Kafka 客户端
  可删；amqp_url/kafka_bootstrap 判定层保留。
- 入口：text-tools amqp-url-check +
  kafka-bootstrap-check Hughes 点得到（只解析
  不连接、不回显凭证）。
- 配套同批：NOTICE/oss-registry（MPL-2.0 裁定
  入册）/SBOM（两包 purl 在册，无新 shipped 依赖
  不 regen，--check 绿）/守卫
  tests/test_queue_face.py/面台账/哈希闭包
  packaging/ci-queue-poc-requirements.txt（两包
  零必需依赖，PyPI 文件 digest 全哈希）。
- 真跑：queue-verify run 53220892568 success
  （SHA 5ebd222df；首轮 53220549197 红根因 pika
  1.5.2 confirm 模式 basic_publish 成功返回
  None、nack 走异常，断言改 is not False 修绿）：
  pika confirm_delivery/exchange/queue/bind/
  publish/get/ack/nack/删队列删交换机对
  rabbitmq:4.1-alpine digest 钉版 fixture PASS；
  kafka-python admin 建/列/删 topic + producer
  acks=all + consumer poll/commit 对
  apache/kafka:4.0.0 digest 钉版单节点 KRaft
  fixture PASS。生产 RabbitMQ/Kafka 集群/TLS/
  auth、真用户消息 NOT_VERIFIED。
- 五条件：真装✓ 真跑✓（POC 面）入口✓ 配套✓
  CI△（本 workflow 绿，整仓终态另计）。不销账，
  QG 独立验收欠。

## notify/cache面（2027-01-01，SBOM赢家批次8，不销账）
- 许可证先行裁定：ntfy 上游双许可 Apache-2.0/GPL-2.0，
  选 Apache-2.0 路径，GPL 代码不拿不改不分发；官方镜像
  binwiederhier/ntfy:v2.41.0 digest 钉版仅 Actions 临时
  fixture，单出口 src/common/ntfy_status.py。Valkey
  server BSD-3-Clause 赢缓存服务端面；Redis server 8+
  AGPLv3 受限永不拿、不随包、不作 CI fixture、只学
  设计。官方客户端 valkey-py 6.2.0 MIT 整套官方用法
  CI 哈希闭包真跑、不随包——redis-py（MIT）已是 shipped
  RESP 客户端器官且与 Valkey 协议兼容，第二 shipped
  客户端即重复器官不装。单出口
  src/common/valkey_status.py。Jarvis 通知/缓存权威仍
  自有审批/outbox + 本地状态/SQLite，不冒充生产接线。
- 删自研 0 行（如实）：无自研推送服务器/缓存服务器可删；
  cache_value 判定层保留。
- 入口：text-tools ntfy-check + valkey-check Hughes
  点得到（只查状态不启动 Docker、不连主题/服务器、
  不发消息）。
- 配套同批：NOTICE/oss-registry（双许可选路 + AGPL
  裁定入册，shipped:false）/SBOM（无新 shipped 依赖
  不 regen，守卫断言两 purl 不在册）/守卫
  tests/test_notify_cache_face.py 4 passed/面台账/
  哈希闭包 packaging/ci-notify-cache-poc-
  requirements.txt（valkey 零必需依赖，PyPI 文件
  digest 全哈希）。缓冲 upcoming 空同批补批次9种子
  （security-scan gitleaks+trivy），scheduler 21 passed。
- 真跑：notify-cache-verify run 53223939125 success
  首轮绿（SHA cb6c045ea）：ntfy serve + /v1/health +
  HTTP POST publish（Title/Priority/Tags）+ JSON
  subscribe stream 实收 + poll/cache replay PASS；
  valkey-py ping/info 9.2.2/set/get/expire/ttl/hash/
  list/pipeline/Lua eval/pubsub/delete 对
  valkey/valkey:9.2.2-alpine digest 钉版 fixture PASS。
  生产 ntfy host/auth/TLS、真手机 push、生产 Valkey
  集群/TLS/auth/持久化 NOT_VERIFIED。
- 五条件：真装✓ 真跑✓（POC 面）入口✓ 配套✓
  CI△（本 workflow 绿，整仓终态另计）。不销账，
  QG 独立验收欠。

## security-scan面（2027-01-01，SBOM赢家批次9，不销账）
- 许可证先行裁定：gitleaks MIT、trivy Apache-2.0，均
  CI/dev 门禁工具不随包。既有半成品核销不重复开发：
  面10 已整套升级钉版（gitleaks 8.30.1 官方 tarball
  sha256 + 官方 pre-commit hook、trivy 0.77.0 官方镜像
  digest、ci/ci-cd/tools-verify/security_gate 同钉、
  .gitleaks.toml+baseline、.trivyignore 零条目、SBOM
  excluded 登记、NOTICE/registry 在册）。本批补缺：
  专用 security-scan-verify 整套官方用法真跑、单出口
  gitleaks_status/trivy_status、text-tools
  gitleaks-check + trivy-check Hughes 入口（只查状态
  不执行扫描/不启动 Docker/不读密钥）、批次守卫
  tests/test_security_scan_face.py 5 passed、NOTICE/
  registry 证据同批、批次10 eval 种子，scheduler
  21 passed。
- 删自研 0 行（如实）：运行期 leak_scan 与 sbom_value
  判定层是产品契约非第二扫描器，不删。
- 真跑：security-scan-verify run 53227348822 success
  （SHA bb21f70e7）15/15 PASS：gitleaks tarball sha256、
  dir 干净过/植入假钥匙 exit1 且报告脱敏、stdin 与
  git 历史植入均检出脱敏；trivy fs 干净过、漏洞钉版
  pillow 9.0.0 HIGH/CRITICAL exit1、secret 检出脱敏、
  config misconfig Dockerfile exit1。红根因三轮已修：
  植入 AWS 后缀含 8/9 超上游 A-Z2-7 字符集永不命中
  （security_gate 自检同根潜伏同修）、trivy root 缓存
  清理 PermissionError 掩盖结果改 runner uid +
  --cache-dir。生产密钥轮换、registry 镜像扫描、DB
  镜像 NOT_VERIFIED。
- 五条件：真装✓ 真跑✓（POC 面）入口✓ 配套✓
  CI△（本 workflow 绿，整仓终态另计）。不销账，
  QG 独立验收欠。

## 记忆面分工（2027-01-01，SBOM赢家批次12，不销账）
- 范围纠正：DB 旧文 crawl4ai+docling 作废（crawl4ai 面7
  落选已删、docling 批次4 已闭环）；本批 graphiti+hindsight
  记忆面赢家分工，mem0 面2 已核。
- 许可证先行逐家核原文：graphiti-core 1.0.1 Apache-2.0
  （官方 wheel LICENSE 逐字，Copyright Zep Software）、
  relate-db 1.0.1 Apache-2.0（wheel LICENSE 逐字）、
  hindsight-client 1.4.1 MIT（wheel LICENSE 逐字，Copyright
  (c) 2025 Vectorize AI, Inc.）。falkordblite extra 含
  SSPL/AGPL 严守不装。
- 分工裁定防第二权威：mem0=knowledge 层抽取/召回；
  graphiti[relate]=kernels/memory 唯一权威下的时序事实
  图谱后端（已接线，本批补单出口 graphiti_status +
  graphiti-check 入口 run 隔离临时图真跑存/查/Space
  隔离/失效，不联网不用模型，遥测导入前强制关）；
  hindsight=retain/recall/reflect 仅官方客户端、默认关
  （服务端 Postgres+pgvector+LLM 是整套记忆系统，随包/
  默认开即第二记忆真相，不装不默认开），单出口
  hindsight_status + hindsight-check 入口 probe 只查主人
  自配服务器 /version，不读不写记忆、密钥不回显。
- 删自研 0 行（如实）：手写 SemanticMemoryNetwork 已于
  graphiti 落地时删除，本批两面无自研余面可删。
- 配套同批：NOTICE/oss-registry/SBOM（两家已在册，
  regen 核对）/守卫 tests/test_memory_faces_batch12.py/
  四类队列（两家留1类分工登记）/哈希闭包
  packaging/ci-memory-faces-poc-requirements.txt（uv.lock
  闭包 41 包）/tools-verify 步。批次13 altair+cdp-use
  种子已在册（6cb00fce2）。
- 真跑：tools-verify run 53234682889 success
  （SHA 6b54a99b1，batch12 步绿）：graphiti stored=1
  recalled=1 other_space=0 invalidated=True after=0
  PASS；hindsight api_version=1.4.1 features
  observations=True/worker=True PASS（官方客户端
  /version 线格式，本地 stub 官方形状）。真模型
  episode 抽取、真 Hindsight 服务器
  retain/recall/reflect NOT_VERIFIED。
- 五条件：真装✓（CI 哈希闭包真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 图表规格/CDP协议面分工（2027-01-01，SBOM赢家批次13，不销账）
- 许可证先行逐家核原文：altair 6.4.0 BSD-3-Clause
  （官方 wheel LICENSE 逐字，Copyright (c) 2015-2025
  Vega-Altair Developers）、cdp-use 1.4.5 MIT（官方 wheel
  LICENSE 逐字，Copyright (c) 2024 Browser Use）。
- 分工裁定防第二权威：altair=声明式 Vega-Lite 图表规格
  唯一权威（单出口 src/common/chart_spec.py + 可点入口
  chart-spec 四种 mark）；ECharts=工具图表 SSR 渲染
  （面6）、uPlot=设置用量岛不变，chart.js 面6落选不装。
  cdp-use=离线 CDP 协议知识唯一权威（单出口
  src/common/cdp_protocol.py + 可点入口 cdp-method-check，
  产品路径永不连浏览器、无 stealth）；Playwright=唯一
  浏览器引擎、chrome-devtools-mcp=MCP 预置（面4）不变，
  browser-use 全栈不拿。
- 删自研 0 行（如实）：两面无手写图表规格表/CDP 方法表
  余面，单出口早已委托官方包，本批补整套官方真跑证据。
- 配套同批：NOTICE/oss-registry/SBOM（两家已在册，
  regen 核对）/守卫 tests/test_chart_cdp_batch13.py/
  四类队列（两家留1类分工登记）/哈希闭包
  packaging/ci-chart-cdp-poc-requirements.txt（uv.lock
  闭包 19 包）/tools-verify 步。缓冲 upcoming 空，
  批次14 ruff+ty 种子已补（scheduler SEED）。
- 真跑：tools-verify run 53237501004 success
  （SHA 7892fb2b3，batch13 步绿）：altair version=6.4.0
  四 mark 单出口 + 官方 layer/transform 规格
  layered_bytes=644 PASS；cdp-use methods=
  [Browser.getVersion, Page.navigate] events=1 PASS
  （官方 CDPClient send/register/event，本地线格式
  stub）。真 Chrome DevTools 端点 NOT_VERIFIED。
- 五条件：真装✓（CI 哈希闭包真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## lint/type面分工（2027-01-01，SBOM赢家批次14，不销账）
- 许可证先行逐家核原文：ruff 0.17.4 MIT（官方 wheel
  LICENSE 逐字，Copyright (c) 2022 Charles Marsh；uv.lock
  dev 钉版，状态预置注记的 0.17.8 是新版 release tarball，
  本批以锁内版真跑不冒充新版）、ty 1.5.0 MIT（官方 wheel
  LICENSE 逐字，Copyright (c) 2025 Astral Software Inc.）。
- 分工裁定防第二权威：ruff=Python lint/format 唯一权威
  （[tool.ruff] 单一配置、uv.lock dev 依赖，单出口
  ruff_status + 可点入口 ruff-check 状态-only 审批门不变）；
  ty=类型检查赢家整套官方真跑证明，但本批不作第二仓门
  ——mypy 留 tools-verify 类型探针，待 QG/Hughes 切门裁定，
  不对存量加 repo-wide ty 门造红。单出口 ty_status +
  可点入口 ty-check 状态-only 不变。
- 删自研 0 行（如实）：两面无手写 linter/类型检查器余面。
- 配套同批：NOTICE/oss-registry/SBOM（ruff 已在锁内、
  ty 预置登记，regen 核对）/守卫
  tests/test_lint_type_batch14.py/四类队列（两家留1类
  分工登记）/哈希闭包
  packaging/ci-lint-type-poc-requirements.txt（2 包，
  ruff 哈希对 uv.lock、ty 哈希对官方 PyPI）/tools-verify
  步。缓冲 upcoming 空，批次15 biome+oxc 种子已补
  （scheduler SEED）。
- 真跑：tools-verify run 53238698695 success
  （SHA ddd72c22f，batch14 步绿）：ruff version=0.17.4
  codes=[F401] fix/format/rule PASS；ty version=1.5.0
  good=pass bad=invalid-assignment diagnostics=1 PASS。
  repo-wide ty 门切换 NOT_VERIFIED（待 QG/Hughes 裁定）。
- 五条件：真装✓（CI 哈希真装）真跑✓（POC 面）入口✓
  配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 前端lint面分工（2027-01-01，SBOM赢家批次15，不销账）
- 许可证先行逐家核原文：@biomejs/biome 2.6.12
  MIT OR Apache-2.0（npm tarball LICENSE-MIT 逐字，
  Copyright (c) 2023 Biome Developers and Contributors；
  frontend devDependency 钉版）、oxlint 1.100.0 MIT
  （npm tarball LICENSE 逐字，Copyright (c) 2024-present
  VoidZero Inc. & Contributors、Copyright (c) 2023
  Boshen；状态预置钉版）。
- 分工裁定防第二权威：biome=前端 lint/format 唯一权威
  （frontend/biome.json 单一配置、lint:biome 脚本，单
  出口 biome_status + 可点入口 biome-check 状态-only
  审批门不变）；oxc/oxlint=整套官方真跑证明，但本批
  不作第二仓门——不加 oxlint devDependency/仓门，待
  QG/Hughes 切门裁定，不对存量加 repo-wide oxlint 门
  造红。单出口 oxc_status + 可点入口 oxc-check
  状态-only 不变。
- 删自研 0 行（如实）：两面无手写 linter/formatter
  余面。
- 配套同批：NOTICE/oss-registry/SBOM（biome 已在册，
  oxlint 预置登记同 ty 先例，regen 核对）/守卫
  tests/test_frontend_lint_batch15.py/四类队列（两家
  留1类分工登记）/tools-verify 步（POC 临时前缀
  npm 钉版整装）。缓冲 upcoming 空，批次16
  esbuild+rolldown 种子已补（scheduler SEED）。
- 真跑：待 tools-verify 终态回填（NOT_VERIFIED）。
  repo-wide oxlint 门切换 NOT_VERIFIED（待 QG/Hughes
  裁定）。
- 五条件：真装△ 真跑△（POC 面待终态）入口✓ 配套✓
  CI△。不销账，送 QG。

## 前端打包面分工（2027-01-01，SBOM赢家批次16，不销账）
- 许可证先行逐家核原文：esbuild 0.28.2 MIT（npm
  tarball LICENSE.md 逐字，Copyright (c) 2020 Evan
  Wallace；frontend devDependency 钉版）、rolldown
  1.6.0 MIT（npm tarball LICENSE 逐字，Copyright (c)
  2024-present VoidZero Inc. & Contributors，
  THIRD-PARTY-LICENSE 已注；状态预置钉版）。
- 分工裁定防第二权威：vite ^5.4.10=前端构建唯一权威
  （全部 frontend build:* 脚本 vite build，本批不换）；
  esbuild=vite 下 minifier 权威（钉版 devDependency、
  vite 配置 minify: "esbuild"，单出口 esbuild_status +
  可点入口 esbuild-check 状态-only 审批门不变）；
  rolldown=整套官方真跑证明，但本批不作第二打包
  权威——不加 rolldown devDependency/配置/构建脚本，
  待 QG/Hughes 切门裁定。单出口 rolldown_status +
  可点入口 rolldown-check 状态-only 不变。
- 删自研 0 行（如实）：两面无手写 bundler/minifier
  余面。
- 配套同批：NOTICE/oss-registry/SBOM（esbuild 已在册
  devDependency，rolldown 预置登记同 oxlint 先例，
  regen 核对）/守卫
  tests/test_frontend_bundler_batch16.py/四类队列（两家
  留1类分工登记）/tools-verify 步（POC 临时前缀
  npm 钉版整装）。缓冲 upcoming 空，批次17
  vite+uv 种子已补（scheduler SEED）。
- 真跑：tools-verify run 53241883860 success
  （SHA a70a4224c，batch16 步绿）：esbuild
  version=0.28.2 bundle+minify=node:5
  transform=ts-stripped bad=unresolved PASS；rolldown
  version=1.6.0 bundle+minify=node:5 bad=unresolved
  PASS。vite→rolldown 切换 NOT_VERIFIED（待
  QG/Hughes 裁定）。
- 五条件：真装✓（CI npm 钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 工具链权威面分工（2027-01-01，SBOM赢家批次17，不销账）
- 许可证先行逐家核原文：vite 5.4.21 MIT（npm tarball
  LICENSE.md 逐字，Copyright (c) 2019-present, VoidZero
  Inc. and Vite contributors，包内 bundled 依赖许可证
  Apache-2.0/BSD-2-Clause/BlueOak-1.0.0/CC0-1.0/ISC/MIT
  已注；frontend devDependency ^5.4.10、package-lock
  钉 5.4.21）、uv 0.14.0 MIT OR Apache-2.0（wheel
  LICENSE-MIT 逐字，Copyright (c) 2025-2026 Astral
  Software Inc.、Copyright (c) 2026 OpenAI，另
  LICENSE-APACHE；旧 Apache-2.0 单写登记本批订正，
  uv_status/uv-check/registry/NOTICE 同批改）。
- 分工裁定防第二权威：vite=前端构建唯一权威（全部
  frontend build:* 脚本 vite build，本批补单出口
  vite_status + 可点入口 vite-check 状态-only 审批门）；
  rolldown 维持批次16 证明未切换，不作第二打包权威。
  uv=Python 包/项目锁面唯一权威（uv.lock、CI 哈希钉版
  装入，单出口 uv_status + 入口 uv-check 状态-only
  不变）；pip 只作哈希钉版 CI 安装器，不作第二解析器。
- 删自研 0 行（如实）：两面无手写 bundler/解析器余面，
  本批只补 vite 单出口/入口/registry 缺口与整套真跑。
- 配套同批：NOTICE/oss-registry（vite 新增登记、uv
  许可证订正）/SBOM（regen 核对）/守卫
  tests/test_toolchain_authority_batch17.py/四类队列
  （两家留1类分工登记）/tools-verify 步（POC 临时前缀
  npm/pip 钉版整装，uv 优先用 CI 哈希钉版）。缓冲
  upcoming 空，批次18 polars+duckdb 种子已补
  （scheduler SEED）。
- 真跑：tools-verify run 53243363425 success
  （SHA 59ae4a5ad，batch17 步绿）：vite version=5.4.21
  build=dist marker=jarvis-vite-poc bad=unresolved PASS；
  uv version=0.14.0 init+lock+sync+run=5 pip-list=ok
  compile=packaging==24.2 bad=unresolved PASS。
  vite→rolldown 切换、uv 正式包内置 NOT_VERIFIED
  （待 QG/Hughes 裁定）。
- 五条件：真装✓（CI npm/pip 钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 数据引擎面分工（2027-01-01，SBOM赢家批次18，不销账）
- 许可证先行逐家核原文：polars 2.2.0 MIT（wheel
  licenses/LICENSE 逐字，Copyright (c) 2025 Ritchie
  Vink、Copyright (c) 2024 (Some portions) NVIDIA
  CORPORATION & AFFILIATES；付费 Nanook 永不拿；
  dataframe extra 精确钉版、uv.lock 钉 2.2.0）、duckdb
  2.0.1 MIT（wheel licenses/LICENSE 逐字，Copyright
  2018-2026 Stichting DuckDB Foundation；analytics
  extra >=2.0.0,<3.0.0、uv.lock 钉 2.0.1）。
- 分工裁定防第二权威：polars=dataframe/lazy 查询面
  （单出口 polars_status + 入口 polars-check 状态-only
  不变）；duckdb=用量账本 SQL 只读聚合唯一权威（单
  出口 analytics_query 全仓唯一 import duckdb，SQLite
  账本唯一真相、内存聚合不落账，本批补可点入口
  duckdb-check 状态-only）。两面互不替代。
- 删自研 0 行（如实）：无手写 dataframe/SQL 引擎余面，
  本批只补 duckdb 入口缺口与整套真跑交叉证明。
- 配套同批：NOTICE/oss-registry（两家批次18 分工
  登记）/SBOM（regen 核对）/守卫
  tests/test_data_engine_batch18.py/四类队列（两家
  留1类分工登记）/tools-verify 步（哈希钉版
  packaging/ci-data-engine-poc-requirements.txt 整装）。
  缓冲 upcoming 空，批次19 langgraph+langfuse 种子
  已补（scheduler SEED）。
- 真跑：tools-verify run 53245019944 success
  @f255b1ef5，polars+duckdb 步绿（哈希钉版整装、
  lazy/SQL/parquet、SQL/quantile/parquet、同夹具
  totals 交叉一致）；本地 POC 先行同绿。真实用户
  数据集 NOT_VERIFIED（待 QG/Hughes 裁定）。
- 五条件：真装✓（CI 哈希钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## Agent 图/追踪面分工（2027-01-01，SBOM赢家批次19，不销账）
- 许可证先行逐家核原文：langgraph 1.3.6 MIT（wheel
  licenses/LICENSE 逐字，Copyright (c) 2024 LangChain,
  Inc.；uv.lock 传递钉 1.3.6、非直接运行依赖）、
  langfuse SDK 5.4.0 MIT（wheel licenses/LICENSE 逐字，
  Copyright (c) 2022 Finto Technologies；服务端/ee
  企业代码永不拿，pyproject 直接声明 >=5.4.0、uv.lock
  钉 5.4.0）。
- 分工裁定防第二权威：langgraph=整套官方真跑证明
  （StateGraph 条件边/InMemorySaver 检查点/interrupt
  恢复/状态历史），但 B-15 shadow 已删不复活、src
  零 langgraph import、Jarvis Agent 循环留运行权威，
  本批只补单出口 langgraph_status + 可点入口
  langgraph-check 状态-only，切换待 QG/Hughes 裁定；
  langfuse=LLM 可观测 SDK 唯一权威（单出口
  langfuse_status + 入口 langfuse-check 状态-only
  不变），OTel 留唯一追踪权威、Opik 留 LLM 评估
  权威。两面互不替代：图执行证明归 langgraph POC，
  LLM 追踪归 langfuse SDK。
- 删自研 0 行（如实）：无手写图引擎/tracing 客户端
  余面可删（shadow 早删），本批只补 langgraph
  入口缺口与整套真跑交叉证明。
- 配套同批：NOTICE/oss-registry（两家批次19 分工
  登记）/SBOM（langgraph 组件缺口补齐 regen 核对、
  langfuse 已在册）/守卫
  tests/test_agent_graph_tracing_batch19.py/四类队列
  （两家留1类分工登记）/tools-verify 步（哈希钉版
  packaging/ci-agent-graph-tracing-poc-requirements.txt
  整装）。缓冲 upcoming 空，批次20 temporal+faststream
  种子已补（scheduler SEED）。
- 真跑：tools-verify run 53248189680 success
  @3b0af6b50，langgraph+langfuse 步绿（哈希钉版整装、
  图 interrupt 恢复 total=50、span/generation/score
  捕获 score=50 交叉一致）；本地 POC 先行同绿。真
  Langfuse host+密钥、Agent 循环切换 langgraph
  NOT_VERIFIED（待 QG/Hughes 裁定）。
- 五条件：真装✓（CI 哈希钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 持久/消息面分工（2027-01-01，SBOM赢家批次20，不销账）
- 许可证先行逐家核原文：temporalio 1.38.0 MIT（上游
  LICENSE 逐字，Copyright (c) 2022 Temporal Technologies
  Inc. All rights reserved.；非直接运行依赖、钉版预置）、
  faststream 0.7.9 Apache-2.0（上游 LICENSE 逐字，传递
  fast-depends 3.1.0 MIT；pyproject 直接声明 >=0.7.9、
  uv.lock 钉 0.7.9）。
- 分工裁定防第二权威：temporal=整套官方真跑证明
  （time-skipping WorkflowEnvironment/Worker/activity/
  signal/query/耐久定时跳过），但须常驻 server 集群，
  DBOS 留唯一持久 checkpoint 面（面8已交付
  src/workflow/durable.py）、engine/store 留工作流权威，
  本批只补单出口 temporal_status + 可点入口
  temporal-check 状态-only，src 零 temporalio import，
  切换待 QG/Hughes 裁定；faststream=类型化消息框架/
  AsyncAPI 唯一权威（单出口 faststream_spec + 入口
  faststream-spec-check 不变），各协议客户端
  （nats-py/pika/kafka-python）与 LocalScheduler+SQLite
  outbox 留消息真相。两面互不替代：持久执行证明归
  temporal POC，类型化消息归 faststream。
- 删自研 0 行（如实）：无手写持久引擎/消息框架余面
  可删（手写 checkpoint 早删），本批只补 temporal
  入口缺口与整套真跑交叉证明。
- 配套同批：NOTICE/oss-registry（两家批次20 分工
  登记，temporalio 新登记）/SBOM（temporalio 组件缺口
  补齐 regen 核对、faststream 已在册）/守卫
  tests/test_durable_messaging_batch20.py/四类队列
  （两家留1类分工登记）/tools-verify 步（哈希钉版
  packaging/ci-durable-messaging-poc-requirements.txt
  整装）。缓冲 upcoming 空，批次21 pipecat+livekit-agents
  种子已补（scheduler SEED）。
- 真跑：tools-verify Actions 终态待推恢复分支验，CI
  绿前五条件 CI 项标待验；本地未装 temporalio
  （执行风险检查拦本地 wheel 处理，真装真跑只走
  Actions 哈希钉版）。真 Temporal server 集群、持久面
  切换 temporal NOT_VERIFIED（待 QG/Hughes 裁定）。
- 五条件：真装△（Actions 哈希钉版待验）真跑△（POC
  面待 Actions 终态）入口✓ 配套✓ CI△（待 Actions
  终态，整仓终态另计）。不销账，送 QG。

## 实时语音面分工（2027-01-01，SBOM赢家批次21，不销账）
- 许可证先行逐家核原文：pipecat-ai 1.19.0 BSD-2-Clause
  （wheel LICENSE 逐字，Copyright (c) 2024-2026, Daily；
  非直接运行依赖、钉版预置）、livekit-agents 1.9.8
  Apache-2.0（wheel License-Expression、源码头 Copyright
  2023 LiveKit, Inc.；非直接运行依赖、钉版预置）。
- 分工裁定防第二权威：现 src/voice session 管线（含全双工
  打断）留唯一实时权威，sherpa-onnx 留唤醒/VAD/声纹引擎、
  faster-whisper 留唯一随包 STT、FunASR 留后路预置、
  livekit-api 2.1.0 留随包房间/令牌 SDK；pipecat=管线框架
  整套官方真跑证明（Pipeline/PipelineWorker/WorkerRunner/
  FrameProcessor 转写帧计数），livekit-agents=房间智能体
  框架整套官方真跑证明（Agent/ChatContext/function_tool/
  分句，同夹具 total 交叉一致），两家均只补单出口
  pipecat_status/livekit_agents_status + 可点入口
  pipecat-check/livekit-agents-check 状态-only，src 零
  pipecat/livekit.agents import。闭包与锁冲突实证：
  openai>=3.19 vs 锁 2.54.0、json-repair==0.63.5 vs 锁
  0.64.10，故不进运行依赖。切换/真房间待 QG/Hughes 裁定
  与真机麦克风/扬声器验收 NOT_VERIFIED。
- 删自研 0 行（如实）：无手写实时管线/房间智能体余面可删，
  本批只补两家入口缺口与整套真跑交叉证明；B08 守卫同步
  更新为 guarded 预置口径（仍钉 pyproject/requirements/
  src/voice 零 pipecat）。
- 配套同批：NOTICE/oss-registry（两家批次21 分工登记，
  livekit-agents 新登记、pipecat-ai 转 guarded）/SBOM
  （两家组件缺口补齐 regen 核对）/守卫
  tests/test_realtime_voice_batch21.py/四类队列（两家留
  1类分工登记）/tools-verify 步（哈希钉版
  packaging/ci-realtime-voice-poc-requirements.txt
  整装）。缓冲 upcoming 空，批次22 nats-py+kafka-python
  种子已补（scheduler SEED）。
- 真跑：tools-verify run 53260704009 success @fbbc2d8f0，
  pipecat+livekit-agents 步绿（哈希钉版整装 87 包、
  pipecat frames words=7/7 total=14、livekit-agents
  tool=count_words sentences=2 total=14 交叉一致）；
  本机轻量未装两家重包。真 WebRTC/电话传输、真 LiveKit
  房间、真机麦克风/扬声器 NOT_VERIFIED（待 QG/Hughes
  裁定）。
- 五条件：真装✓（CI 哈希钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 本地推理面分工（2027-01-01，SBOM赢家批次22，不销账）
- 许可证先行逐家核原文：ollama v0.40.26 MIT（上游
  LICENSE 逐字，Copyright (c) Ollama；linux amd64 官方
  资产 1757318934 字节 sha256 af4d3fd9 钉版）、llama.cpp
  b13895 MIT（上游 LICENSE 逐字，Copyright (c) 2023-2026
  The ggml authors；ubuntu-x64 官方资产 24937604 字节
  sha256 81ceae9d 钉版）。小模型 smollm:135m
  （SmolLM-135M Apache-2.0，模型层 91727296 字节 sha256
  eb2c714d 钉版）只在 CI 下载真跑，不进仓不随包，无大
  权重随包。
- 分工裁定防第二权威：现 src/ai provider 归一层 +
  local_model 回落留唯一模型权威；ollama=本地运行器整套
  官方真跑证明（serve/version/pull/tags/show/generate/
  未知模型 404），单出口 ollama_status + 可点入口
  ollama-check 状态-only 不变，src 零 ollama import、
  pyproject 零 ollama 依赖；llama.cpp=原生推理引擎整套
  官方真跑证明（llama-server /health/props/completion，
  加载 ollama 拉取的同一 sha256 钉版 GGUF blob 双引擎
  同权重交叉），单出口 llama_cpp_status（补钉 b13895）+
  入口 llama-cpp-check 状态-only，llama-cpp-python 留
  可选 local-model extra、src 唯一 llama_cpp import 仍
  src/ai/local_model.py 守卫回落。真大模型/真机 GPU/
  切换本地权威 NOT_VERIFIED（待 QG/Hughes 裁定）。
- 删自研 0 行（如实）：无手写本地推理引擎余面可删，
  本批只补两家整套真跑交叉证明与 llama 钉版缺口。
- 配套同批：NOTICE/oss-registry（两家批次22 分工
  登记）/SBOM（ollama+llama.cpp 组件缺口补齐 regen
  核对）/守卫 tests/test_local_inference_batch22.py/
  四类队列（两家留1类分工登记）/tools-verify 步（官方
  资产 sha256 钉版整装，job 超时 20→30 分钟容 1.76GB
  资产下载）。缓冲 upcoming 空，批次23 threejs+r3f
  种子已补（scheduler SEED，核重复：nats/kafka 批次
  5/7、ollama/llama.cpp 本批）。
- 真跑：tools-verify run 53262218767 success @1de02653c，
  ollama+llama.cpp 步绿（两资产 sha256 OK、ollama
  0.40.26 smollm:135m family=llama eval_count=16、未知
  模型 404、llama.cpp b13895 同 blob tokens=16、
  blob_sha256=ok）；本机 1.5 核未装两家重资产。真大
  模型/GPU/切换 NOT_VERIFIED（待 QG/Hughes 裁定）。
- 五条件：真装✓（CI 哈希钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 3D前端面分工（2027-01-01，SBOM赢家批次23，不销账）
- 许可证先行逐家核原文：three 0.188.0 MIT（Copyright
  (c) 2010-2026 three.js authors，全文
  docs/compliance/licenses/ThreeJs-MIT.txt，npm sha512
  integrity 钉版）、@react-three/fiber 8.18.0 MIT（上游
  LICENSE 逐字，Copyright (c) 2019-2025 Poimandres；npm
  tarball 只有 MIT licence 字段、无 LICENSE 文件，如实
  注记；sha512 integrity 钉版）。官方无头渲染器
  @react-three/test-renderer 8.2.4（MIT，同 monorepo）
  只在 CI 真跑，不进仓不随包。
- 分工裁定防第二权威：three 留唯一随包 3D 引擎权威
  （frontend package-lock 钉 r188、懒 chunk
  living-3d.js、render_value THREE_PINNED_REVISION +
  refuse_second_engine），单出口 three_status（本批补）+
  可点入口 three-check 状态-only，3D 办公室二级视图为
  随包可点入口；r3f=three 之上 React 渲染层整套官方
  真跑证明（声明式两 mesh 场景/reconciler diff/useFrame
  advance/unmount，与 three 命令式同场景 mesh 数交叉），
  peer react >=18 <19 配随包 react 18.3.1（fiber/react
  大版本 8<->18），单出口 r3f_status（本批补）+ 入口
  r3f-check 状态-only，不加 frontend 依赖、不作第二
  场景/UI 权威，声明式接线待 QG/Hughes 裁定。真
  WebGL/GPU/真用户场景 NOT_VERIFIED。
- 删自研 0 行（如实）：无手写 3D 引擎余面可删，命令式
  living3d chunk 为随包场景权威不变，本批只补两家整套
  真跑交叉证明与单出口/入口/SBOM 缺口。
- 配套同批：NOTICE/oss-registry（两家批次23 分工
  登记，r3f 新登记 frontend-3d excluded）/SBOM（r3f
  组件缺口补齐 regen+--check，three 随包组件已在）/
  守卫 tests/test_three_r3f_batch23.py/四类队列（两家
  留1类分工登记）/tools-verify 步（npm 精确版+sha512
  integrity 钉版整装）。缓冲 upcoming 空，批次24
  deno+ortools 种子已补（scheduler SEED，核重复：
  批次1-22 各面与本批 threejs/r3f 已做）。
- 真跑：tools-verify run 53264881331 success @ca67fdff2，
  threejs + r3f 步绿（npm added 23 packages、integrity
  pins ok 5 packages、three revision=188 meshes=2
  ray_dist=4.5 anim_y=1 roundtrip=2 dispose=ok、r3f
  meshes=2 box=2 color=ff0000 rot_y=0.2 moved_x=3
  unmount=ok、THREE_R3F_POC three=0.188.0 r3f=8.18.0
  test-renderer=8.2.4 react=18.3.1 integrity=5）；本机
  守卫预检 8 passed（--noconftest 标注）+ scheduler
  21 passed + ruff F,E9 clean + SBOM regen/--check 绿
  （1253→1254 组件）。真 WebGL/GPU/真用户场景
  NOT_VERIFIED（待 QG/Hughes 裁定）。
- 五条件：真装✓（CI 哈希钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 运行时/求解器面分工（2027-01-01，SBOM赢家批次24，不销账）
- 许可证先行逐家核原文：deno 2.9.10 MIT（上游
  LICENSE.md 逐字，Copyright 2018-2026 the Deno
  authors；linux x64 zip 43,006,120 bytes，sha256
  8ce63c0f2940d01c56d01c24669876398f2308ace98791f0648
  e882e09cb2b63 钉版）、ortools 9.15.6755 Apache-2.0
  （上游 LICENSE 逐字；PyPI wheel 哈希钉版闭包
  packaging/ci-runtime-solver-poc-requirements.txt，
  uv.lock 闭包版本为约束）。
- 分工裁定防第二权威：Node 24.24.0（.nvmrc 钉版，
  随包 sidecar/前端工具链）留 JS/TS 运行时唯一权威，
  deno 整套官方真跑证明（TypeScript 显式 --allow-read
  运行、权限拒绝 fail-closed、deno check）后仍钉版
  预置单出口 deno_status + 可点入口 deno-check
  状态-only，不打包不安装不作第二运行时权威（四类
  队列 3 类落选，证明不升格）；ortools 整套官方真跑
  证明（CP-SAT OPTIMAL + GLOP 线性求解交叉）后钉版
  预置单出口 ortools_status + 入口 ortools-check，
  不进运行依赖、src 零 ortools import、不建求解器
  权威，接线待 QG/Hughes 裁定。两家最优值与 node
  暴力交叉一致（optimum=20）。真用户代码/数据
  NOT_VERIFIED。
- 删自研 0 行（如实）：无手写 JS 运行时/求解器余面
  可删，本批只补两家整套真跑交叉证明与 SBOM 缺口。
- 配套同批：NOTICE/oss-registry（两家批次24 分工
  登记，version preset 订正为钉版）/SBOM（deno+
  ortools 组件缺口补齐 regen+--check）/守卫
  tests/test_deno_ortools_batch24.py/四类队列（deno
  留3类、or-tools 留2类分工登记）/tools-verify 步
  （deno 官方 zip sha256 钉版整装 + ortools 哈希
  钉版闭包）。缓冲 upcoming 空，批次25
  crawl4ai+graphify 种子已补（scheduler SEED，核
  重复：批次1-23 各面与本批 deno/ortools 已做）。
- 真跑：tools-verify run 53266070198 success
  @df625a218，deno+ortools 步绿（deno zip sha256 OK、
  deno optimum=20、权限拒绝 fail-closed、node
  optimum=20、cpsat OPTIMAL x=0 y=10、glop
  optimum=20、DENO_ORTOOLS_POC deno=2.9.10
  ortools=9.15.6755 optimum=20）；本机 POC 先行绿、
  守卫 8 passed（--noconftest 标注）+ scheduler
  21 passed + ruff F,E9 clean + SBOM regen/--check 绿
  （1254→1256 组件）。真用户代码/数据 NOT_VERIFIED
  （待 QG/Hughes 裁定）。
- 五条件：真装✓（CI 哈希钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 评估/STT后路面分工（2027-01-01，SBOM赢家批次25，不销账）
- 许可证先行逐家核原文：opik 2.5.16 Apache-2.0（wheel
  LICENSE 逐字，Copyright (c) Comet ML, Inc；requirements/
  uv.lock 钉版，哈希钉版闭包
  packaging/ci-eval-stt-poc-requirements.txt）、whisper.cpp
  MIT（上游 LICENSE 逐字，Copyright (c) 2023-2026 The
  ggml authors）经 pywhispercpp 1.5.3 MIT（wheel LICENSE
  逐字，Copyright (c) 2023 Abdeladim Sadiki，voice extra
  精确钉版）。QG 批次24 纠正种子：crawl4ai 面7 落选已删、
  graphify 批次11 已交付，旧种子作废改本批。
- 分工裁定防第二权威：opik 留本地启发式指标唯一权威
  （src/evaluation/llm_eval.py，Equals/Contains/
  LevenshteinRatio/IsJson/RegexMatch，track=False +
  OPIK_TRACK_DISABLE/OPIK_ANALYTICS_ENABLE/OPIK_SENTRY_ENABLE
  导入前硬关，分数落用量单一账本 Space 作用域），无
  Opik 服务端、OTel 留唯一追踪权威，单出口 opik_status
  （本批补）+ 可点入口 opik-check 状态-only；whisper-cpp
  整套官方真跑证明（sha256 钉版 ggml-tiny.en 模型 +
  官方 jfk.wav 样本 CI 转写）后仍只作 STT 后路，
  faster-whisper 留唯一随包 STT 权威（src/voice/stt.py），
  单出口 whisper_cpp_status + 入口 whisper-cpp-check，
  模型权重不随包。两面交叉：opik 指标给 whisper 转写
  评分（contains/levenshtein 对已知 JFK 引文）。真用户
  音频/数据与双引擎 score_local 路径 NOT_VERIFIED。
- 删自研 0 行（如实）：无手写评估指标/STT 引擎余面可删，
  本批只补两家整套真跑交叉证明与 opik 单出口/入口、
  pywhispercpp SBOM 缺口。
- 配套同批：NOTICE/oss-registry（两家批次25 分工
  登记）/SBOM（pywhispercpp optional 组件缺口补齐
  1256→1257，opik required 组件已登记不重复）/守卫
  tests/test_opik_whisper_batch25.py/四类队列（两家留
  1类分工登记）/tools-verify 步（模型+样本 sha256
  钉版 + 哈希钉版闭包整装）。缓冲 upcoming 空，批次26
  tauri+netbird 种子已补（scheduler SEED，核重复：
  crawl4ai/graphify 已交付勿再种、批次1-25 各面已做）。
- 真跑：tools-verify run 53268632704 success
  @f8e83569f，opik+whisper-cpp 步绿（模型+样本
  sha256 OK、transcript JFK 引文、OPIK_WHISPER_POC
  opik=2.5.16 pywhispercpp=1.5.3 segments=2
  contains=1.0 levenshtein=1.0000）；守卫 4 passed。
  真用户音频/数据 NOT_VERIFIED。
- 五条件：真装✓真跑✓（POC 面）入口✓配套✓
  CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 桌面壳/组网面分工（2027-01-02，SBOM赢家批次26，不销账）
- 许可证先行逐家核原文：tauri Apache-2.0 OR MIT
  （crates/tauri/LICENSE-MIT 逐字，Copyright (c) 2017 -
  Present Tauri Apps Contributors，LICENSE-APACHE-2.0
  并列；CLI 钉版 @tauri-apps/cli 2.13.1 npm 声明
  Apache-2.0 OR MIT）、netbird 客户端 BSD-3-Clause
  （LICENSE 逐字，Copyright (c) 2022-2026 NetBird GmbH
  & AUTHORS；同文件边界：management/signal/relay/
  combined 为 AGPLv3，服务端绝不随包不运行，客户端
  v0.86.1 linux amd64 tarball sha256 c9a4aa27 钉版）。
- 分工裁定防第二权威：tauri 整套官方真跑证明（官方
  CLI init 脚手架 + build --no-bundle 真编译）后仍钉版
  预置单出口 tauri_status + 可点入口 tauri-check
  状态-only，pywebview 留唯一随包桌面壳权威，不打包
  不作第二壳；netbird 整套官方真跑证明（官方客户端
  version/help 面、status 无守护 fail-closed 不假报
  已连）后钉版预置单出口 netbird_status + 入口
  netbird-check，不建组网权威、真组网须 Hughes setup
  key。真用户应用/真组网 NOT_VERIFIED。
- 删自研 0 行（如实）：无手写桌面壳/组网余面可删，
  本批只补两家整套真跑证明与单出口/入口、SBOM 缺口。
- 配套同批：NOTICE/oss-registry（两家批次26 分工
  登记）/SBOM（tauri+netbird excluded 组件缺口补齐
  regen+--check）/守卫
  tests/test_tauri_netbird_batch26.py/四类队列（两家
  留1类分工登记）/tools-verify 步（netbird tarball
  sha256 钉版 + tauri CLI 钉版 + webkit 构建依赖）。
  缓冲 upcoming 空，批次27 rclone+restic 种子已补
  （scheduler SEED，核重复：批次1-26 各面已做）。
- 真跑：tools-verify run 53271565233 success
  @0ca176e04，tauri+netbird 步绿（netbird tarball
  sha256 OK、TAURI_NETBIRD_POC tauri_cli=2.13.1
  tauri_crate=2.13.1 binary_bytes=11277776
  netbird=0.86.1 mesh=not-joined）；首跑 run
  53270019437 红根因 tauri init 默认 beforeBuildCommand
  npm run build、静态 dist 无 package.json，已清
  beforeBuild/beforeDev 修绿。守卫 8 passed
  （--noconftest 标注）+ scheduler 21 passed + ruff
  F,E9 clean + SBOM regen/--check 绿（1257→1259
  组件）。真用户应用/真组网 NOT_VERIFIED。
- 五条件：真装✓（CI 钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 连接应用/规格脚手架面分工（2027-01-02，SBOM赢家批次27，不销账）
- 许可证先行逐家核原文：google-workspace-cli
  Apache-2.0（googleworkspace/cli release tarball
  LICENSE 逐字 Apache License Version 2.0 January
  2004；v0.22.5 linux x86_64 gnu tarball sha256
  de78ecdb 钉版；社区项目、非 Google 官方支持产品）、
  spec-kit MIT（github/spec-kit LICENSE 逐字 Copyright
  GitHub, Inc.；specify-cli 1.5.1 speckit extra 随
  发行锁、wheel sha256 3b4d533e）。
- 分工裁定防第二权威：gws 整套官方真跑证明（官方
  二进制 version/help、drive+gmail schema 内省、auth
  status none、未授权 Drive 调用 401 authError
  fail-closed）后钉版预置单出口 gws_status + 可点
  入口 gws-check 状态-only，connect_apps/
  connection_center 留唯一连接/凭据权威，不读 Hughes
  凭据不作第二凭据库；spec-kit 整套官方真跑证明
  （官方 uv tool install + specify init --integration
  copilot --non-interactive 脚手架 .specify
  constitution/templates）后单出口 spec_kit_status
  + 入口 spec-kit-check，Jarvis 任务/计划/审批流留
  运行权威不作第二任务权威。真 Workspace 数据/真
  agent 驱动 NOT_VERIFIED。
- 删自研 0 行（如实）：无手写 Google API 客户端/
  规格脚手架余面可删，本批只补两家整套真跑证明与
  单出口/入口、SBOM 缺口（specify-cli SBOM required
  组件已登记不重复）。
- 配套同批：NOTICE/oss-registry（gws 批次27 登记+
  specify-cli 批次27 分工追加）/SBOM（gws excluded
  组件缺口补齐 regen+--check）/守卫
  tests/test_gws_spec_kit_batch27.py/四类队列（gws
  留1类/spec-kit 留2类分工登记）/tools-verify 步
  （gws tarball sha256 钉版 + uv tool specify-cli
  钉版）。缓冲 upcoming 空，批次28 msgspec+aiofiles
  种子已补（scheduler SEED，核重复：批次1-27 各面
  已做、rclone 批次3 落选/restic 批次3 已交付勿再种）。
- 真跑：tools-verify run 53273215797 success
  @825b282d6，gws+spec-kit 步绿（gws tarball sha256
  OK、GWS_SPEC_KIT_POC gws=0.22.5 schema=drive+gmail
  auth=none-401 specify=1.5.1 scaffold=ok files=30）；
  首跑即绿。守卫 12 passed（--noconftest 标注，含
  批次26 守卫种子纠正对齐）+ scheduler 21 passed +
  ruff F,E9 clean + SBOM regen/--check 绿（1259→1260
  组件）。真 Workspace 数据/真 agent 驱动
  NOT_VERIFIED。
- 五条件：真装✓（CI 钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 序列化/异步IO面分工（2027-01-02，SBOM赢家批次28，不销账）
- 许可证先行逐家核原文：msgspec BSD-3-Clause
  （msgspec/msgspec wheel LICENSE 逐字 Copyright (c)
  2021, Jim Crist-Harif；0.23.0 Beta classifier、
  哈希钉版 wheel 闭包）、aiofiles Apache-2.0
  （Tinche/aiofiles wheel LICENSE 逐字 Apache License
  Version 2.0 January 2004、NOTICE Copyright 2016
  Tin Tvrtkovic；25.1.0 哈希钉版、uv.lock 传递在册）。
  种子订正：msgspec 实为四类队列 3 类（功能重复
  落选），种子误写两家皆 2 类，本批按 deno 批次24
  先例留 3 类证明不升格；aiofiles 为 2 类。
- 分工裁定防第二权威：msgspec 整套官方真跑证明
  （Struct、json Encoder/Decoder 类型往返、msgpack
  Encoder/Decoder、convert/to_builtins、坏载荷
  ValidationError fail-closed、stdlib json 交叉一致）
  后钉版预置单出口 msgspec_status + 可点入口
  msgspec-check 状态-only，src/common/json_codec.py
  pydantic-core 留唯一随包 JSON 权威、pydantic 留
  校验权威，src 零 msgspec import 不作第二序列化
  权威；aiofiles 整套官方真跑证明（async open
  读写、异步行迭代、seek/tell、aiofiles.ospath
  exists/getsize、aiofiles.tempfile、同步 pathlib
  交叉一致）后单出口 aiofiles_status + 入口
  aiofiles-check，同步 pathlib + atomic_write 留
  随包文件权威，src 零 aiofiles import，异步接线
  待 QG/Hughes 裁定。真用户数据 NOT_VERIFIED。
- 删自研 0 行（如实）：无手写序列化/异步文件余面
  可删，本批只补两家整套真跑证明与单出口/入口、
  SBOM 缺口（两家均未登记，excluded 组件补齐）。
- 配套同批：NOTICE/oss-registry（msgspec+aiofiles
  批次28 登记）/SBOM（两家 excluded 组件缺口补齐
  regen+--check）/守卫
  tests/test_msgspec_aiofiles_batch28.py/四类队列
  （msgspec 留3类/aiofiles 留2类分工登记）/
  tools-verify 步（哈希钉版 requirements）。缓冲
  upcoming 空，批次29 a2ui+ag-ui 种子已补
  （scheduler SEED，核重复：批次1-28 各面已做、
  a2ui/ag-ui 皆 2 类无登记/入口）。
- 真跑：tools-verify run 53274900293 success
  @1d1762645，msgspec+aiofiles 步绿
  （MSGSPEC_AIOFILES_POC msgspec=0.23.0
  json+msgpack+convert ok bytes=54 aiofiles=25.1.0
  async-io ok size=29）；首跑即绿。守卫 12 passed
  （--noconftest 标注，含批次27 守卫）+ scheduler
  21 passed + ruff F,E9 clean + SBOM regen/--check
  绿（1260→1262 组件）。注：tools-verify workflow
  路径/步编辑被他线 dcfa3140f 同批卷入其提交，
  内容完整在 HEAD，如实登记。真用户数据
  NOT_VERIFIED。
- 五条件：真装✓（CI 哈希钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 智能体界面协议面分工（2027-01-02，SBOM赢家批次29，不销账）
- 许可证先行逐家核原文：a2ui Apache-2.0
  （a2ui-project/a2ui wheel 源码头逐字 Copyright
  2024 Google LLC；a2ui-core 0.10.0 哈希钉版闭包）、
  ag-ui MIT（ag-ui-protocol/ag-ui wheel LICENSE 逐字
  Copyright (c) 2025 Tawkit Inc. / Markus Ecker；
  ag-ui-protocol 1.0.1 哈希钉版闭包）。两家皆四类
  队列 2 类。
- 分工裁定防第二权威：a2ui 整套官方真跑证明
  （BasicCatalog v1.0 18 组件、MessageProcessor
  createSurface/updateComponents/updateDataModel/
  deleteSurface 生命周期、未知 surface
  INTEGRITY_ERROR fail-closed）后钉版预置单出口
  a2ui_status + 可点入口 a2ui-check 状态-only，定版
  工作台留唯一随包界面权威、render_value 留唯一
  agent-UI 判定权威，src 零 a2ui import；ag-ui 整套
  官方真跑证明（typed run/text/tool/state 事件、
  官方 EventEncoder SSE 编码、坏事件
  ValidationError fail-closed、protocol 1.0）后单
  出口 ag_ui_status + 入口 ag-ui-check，event_value
  留唯一事件判定权威，src 零 ag_ui import。真接线
  NOT_VERIFIED。
- 删自研 0 行（如实）：无手写协议余面可删，本批
  只补两家整套真跑证明与单出口/入口、SBOM 缺口
  （两家均未登记，excluded 组件补齐）。
- 配套同批：NOTICE/oss-registry（a2ui+ag-ui 批次29
  登记）/SBOM（两家 excluded 组件缺口补齐
  regen+--check）/守卫
  tests/test_a2ui_agui_batch29.py/四类队列（a2ui/
  ag-ui 留2类分工登记）/tools-verify 步（哈希钉版
  requirements）。缓冲 upcoming 空，批次30
  assistant-ui+anarlog 种子已补（scheduler SEED，
  核重复：批次1-29 各面已做、两家皆 2 类无登记/
  入口）。
- 真跑：tools-verify run 53276404199 success
  @cad832ab6，a2ui+ag-ui 步绿
  （A2UI_AGUI_POC a2ui-core=0.10.0 protocol=1.0
  components=18 surface=lifecycle-ok
  bad=INTEGRITY_ERROR ag-ui-protocol=1.0.1
  protocol=1.0 events=9 sse=ok bad=ValidationError
  total=27）；首跑即绿。守卫 12 passed
  （--noconftest 标注，含批次28 守卫）+ ruff F,E9
  clean + SBOM regen/--check 绿（1262→1264 组件）。
  真接线 NOT_VERIFIED。
- 五条件：真装✓（CI 哈希钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 聊天界面/会议日志面分工（2027-01-02，SBOM赢家批次30，不销账）
- 许可证先行逐家核原文：assistant-ui MIT
  （assistant-ui/assistant-ui npm tarball LICENSE 逐字
  Copyright (c) 2026 AgentbaseAI Inc.；@assistant-ui/react
  0.16.4 sha512 完整性钉版，Assistant Cloud 托管持久化
  不拿）、anarlog MIT 社区层（fastrepl/anarlog LICENSE
  逐字 Copyright (c) 2023-present Fastrepl, Inc.；
  LICENSING.md 路径边界先核，enterprise/** 商业许可
  绝不拿不随包不运行；desktop_v2.0.22 官方 linux
  x86_64 deb sha256 3ee7dff6 钉版）。两家皆四类队列
  2 类。
- 分工裁定防第二权威：assistant-ui 整套官方真跑证明
  （useLocalRuntime 本地 ChatModelAdapter、Thread/
  Message/Composer 原语 jsdom 真渲染、runtime append
  驱动 adapter run、ExportedMessageRepository 往返）
  后钉版预置单出口 assistant_ui_status + 可点入口
  assistant-ui-check 状态-only，定版工作台留唯一随包
  界面权威、chat_value 留唯一消息分支判定权威，不加
  frontend 依赖、src 零 assistant-ui import；anarlog
  整套官方真跑证明（官方 deb 内 anarlog-cli version/
  help/auth status/meetings capabilities、空 base
  doctor fail-closed、MCP initialize + tools/list）后
  单出口 anarlog_status + 入口 anarlog-check，
  note_value 留唯一会议捕获判定权威、Jarvis 笔记留
  随包笔记权威，不作第二会议/笔记权威。真接线/真
  捕获/真转写 NOT_VERIFIED。
- 删自研 0 行（如实）：无手写聊天原语/会议捕获余面
  可删，本批只补两家整套真跑证明与单出口/入口、
  SBOM 缺口（两家均未登记，excluded 组件补齐）。
- 配套同批：NOTICE/oss-registry（assistant-ui+anarlog
  批次30 登记）/SBOM（两家 excluded 组件缺口补齐
  regen+--check，1264→1266 组件）/守卫
  tests/test_assistant_ui_anarlog_batch30.py/四类队列
  （assistant-ui/anarlog 留2类分工登记）/tools-verify
  步（npm sha512 + deb sha256 钉版）。缓冲 upcoming
  空，批次31 astryx+caddy 种子已补（scheduler SEED，
  核重复：批次1-30 各面已做、两家皆 2 类无登记/入口，
  argon2-cffi/astral 已登记声明跳过）。
- 真跑：tools-verify run 53287152532 success
  @5ccefea74，assistant-ui+anarlog 步绿
  （ASSISTANT_UI_ANARLOG_POC assistant-ui=0.16.4
  messages=4 composer=ok export=4 anarlog=2.0.22
  mcp_tools=13 doctor=fail-closed integrity=4
  deb_sha256=3ee7dff655e8）；首跑红五轮根因逐修
  （node24 navigator getter-only、消息仓 plain-object
  API、tmp 子目录未建、桌面二进制缺 GUI 库改发现
  anarlog-cli、run timeout kwarg 冲突、MCP 需本地
  app.db 空 sqlite 夹具）。守卫 12 passed
  （--noconftest 标注，含批次29 守卫+SBOM 组件）+
  ruff F,E9 clean + SBOM regen/--check 绿
  （1264→1266 组件）。真接线/真捕获 NOT_VERIFIED。
- 五条件：真装✓（CI 钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 设计系统/服务器面分工（2027-01-02，SBOM赢家批次31，不销账）
- 许可证先行逐家核原文：astryx MIT
  （meta/astryx npm tarball 内 @astryxdesign/cli
  LICENSE 逐字 Copyright (c) 2026 Meta Platforms,
  Inc.；@astryxdesign/core/theme-neutral/cli 0.7.37
  sha512 完整性钉版，lab 未发布、charts/vega
  canary-only 绝不拿）、caddy Apache-2.0
  （caddyserver/caddy 官方 linux amd64 tarball
  LICENSE 逐字 Apache License Version 2.0 January
  2004；v2.11.9 tarball sha256 5b8cb7fa 钉版，
  xcaddy 浮动插件构建绝不拿）。两家皆四类队列
  2 类。
- 分工裁定防第二权威：astryx 整套官方真跑证明
  （Theme neutral dark、Button/Badge/Card jsdom
  真渲染、click run、官方 CLI component list）后
  钉版预置单出口 astryx_status + 可点入口
  astryx-check 状态-only，定版工作台留唯一随包
  界面权威、render_value.judged_design_system_
  component 留唯一设计组件判定权威，不加
  frontend 依赖、React 19 peer 不随包升级、src
  零 astryx import；caddy 整套官方真跑证明
  （version、list-modules、Caddyfile adapt、
  validate、回环 respond + reverse_proxy 至本地
  后端、坏配置 fail-closed、admin off +
  auto_https off 仅夹具）后单出口 caddy_status +
  入口 caddy-check，proxy_value.judged_https_site_
  exposure 留唯一 HTTPS 暴露判定权威、随包网关
  留唯一服务器权威，不作第二服务器/代理权威。
  真接线/真 TLS/ACME/公网暴露 NOT_VERIFIED。
- 删自研 0 行（如实）：无手写设计组件/服务器
  余面可删，本批只补两家整套真跑证明与单出口/
  入口、SBOM 缺口（两家均未登记，excluded 组件
  补齐）。
- 配套同批：NOTICE/oss-registry（astryx+caddy
  批次31 登记）/SBOM（两家 excluded 组件缺口补齐
  regen+--check，1266→1268 组件）/守卫
  tests/test_astryx_caddy_batch31.py/四类队列
  （astryx/caddy 留2类分工登记）/tools-verify 步
  （npm sha512 + tarball sha256 钉版）。缓冲
  upcoming 空，批次32 caveman+conductor 种子已补
  （scheduler SEED，核重复：批次1-31 各面已做、
  两家皆 2 类无登记/入口，cbor2 已登记声明、
  cloudflare/security-audit-skill 已装 repo skill
  跳过）。
- 真跑：tools-verify run 53289057910 success
  @5ceb4e072，astryx+caddy 步绿
  （ASTRYX_CADDY_POC astryx=0.7.37
  components=180 theme=neutral-dark clicks=1
  caddy=2.11.9 modules=137 adapt=ok validate=ok
  bad=fail-closed health=ok reverse_proxy=ok
  integrity=7 tarball_sha256=5b8cb7faf872）；首跑
  即绿（本地整套 POC 先真跑同绿，/tmp 512M
  tmpfs 首试 ENOSPC 清探针后绿如实记）。守卫 12
  passed（--noconftest 标注，含批次30 守卫+SBOM
  组件）+ scheduler 21 passed + ruff F,E9 clean +
  SBOM regen/--check 绿（1266→1268 组件）。真接线/
  真 TLS/ACME/公网暴露 NOT_VERIFIED。
- 五条件：真装✓（CI 钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 技能/工作流面分工（2027-01-02，SBOM赢家批次32，不销账）
- 许可证先行逐家核原文：caveman Apache-2.0
  （JuliusBrussee/caveman npm tarball LICENSE 逐字
  Apache License Version 2.0 January 2004，NOTICE
  Copyright 2026 Julius Brussee；LICENSING.md 3.0.0
  起全仓 Apache-2.0，Caveman Cloud 商业托管绝不拿；
  @caveman-ai/cli 5.1.0 sha512 完整性钉版）、
  conductor Apache-2.0（conductor-oss python-sdk
  v2.1.0 LICENSE 逐字 Apache License Version 2.0
  January 2004；wheel METADATA License: Apache-2.0
  无 LICENSE 文件如实记，conductor-python 2.1.0
  哈希钉版闭包，Orkes 企业 SaaS 绝不拿）。两家皆
  四类队列 2 类。
- 分工裁定防第二权威：caveman 整套官方真跑证明
  （version JSON、help、status、tools 目录、setup
  --install 配套 Go 二进制 checksum-verified、toon
  encode/decode 往返、compress 计量、未知命令拒绝）
  后钉版预置单出口 caveman_status + 可点入口
  caveman-check 状态-only，context_value.
  judged_compression 留唯一压缩保真判定权威，不作
  代理改流量/登录采集/云端权威，src 零 caveman
  import；conductor 整套官方真跑证明
  （ConductorWorkflow SIMPLE+HUMAN 建流、
  to_workflow_def 序列化往返、TaskDef
  retry/timeout、Configuration 默认 host、execute
  无服务器 fail-closed）后单出口 conductor_status
  + 入口 conductor-check，workflow_value.
  judged_workflow_resume 留唯一持久恢复判定权威、
  随包 scheduler 留唯一工作流权威，不作第二工作流
  引擎。真代理接线/真服务器/崩溃恢复 NOT_VERIFIED。
- 删自研 0 行（如实）：无手写压缩/工作流余面可删，
  本批只补两家整套真跑证明与单出口/入口、SBOM
  缺口（两家均未登记，excluded 组件补齐）。
- 配套同批：NOTICE/oss-registry（caveman+conductor
  批次32 登记）/SBOM（两家 excluded 组件缺口补齐
  regen+--check，1268→1270 组件）/守卫
  tests/test_caveman_conductor_batch32.py/四类队列
  （caveman/conductor 留2类分工登记）/tools-verify
  步（npm sha512 + pip 哈希钉版）。缓冲 upcoming
  空，批次33 excalidraw+geopy 种子已补（scheduler
  SEED，核重复：批次1-32 各面已做、两家皆 2 类无
  登记/入口，cron-descriptor/cua/deepdiff/distro/
  dnspython/e2b/emoji/faker/fast-depends/filetype/
  flashtext/fonttools/ftfy/geographiclib 已登记声明
  或已有入口跳过）。
- 真跑：tools-verify run 53292719941 success
  @ab0d37645，caveman+conductor 步绿
  （CAVEMAN_CONDUCTOR_POC caveman=5.1.0 binaries=7
  toon=roundtrip compress_tokens=201
  bad=unknown-command conductor-python=2.1.0 tasks=3
  kinds=SIMPLE,HUMAN,SIMPLE bad=execute-fail-closed
  total=10）；首跑 run 53291203197 红一轮根因修绿
  （compress 统计 JSON 在 CI 非 stdout 末行，改全行
  扫描解析）。守卫 12 passed（--noconftest 标注，
  含批次31 守卫+SBOM 组件）+ scheduler 21 passed +
  ruff F,E9 clean + SBOM regen/--check 绿
  （1268→1270 组件）。真代理接线/真服务器/崩溃恢复
  NOT_VERIFIED。
- 五条件：真装✓（CI 钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 白板/地理面分工（2027-01-02，SBOM赢家批次33，不销账）
- 许可证先行逐家核原文：excalidraw MIT
  （excalidraw/excalidraw 上游 v0.18.1 LICENSE 逐字
  Copyright (c) 2020 Excalidraw；npm tarball
  package.json license MIT、无 LICENSE 文件如实记，
  Excalidraw+ 托管协作绝不拿；@excalidraw/excalidraw
  0.18.1 sha512 完整性钉版）、geopy MIT（geopy/geopy
  wheel licenses/LICENSE 逐字 Copyright (c) 2006-2018
  geopy authors，geopy 2.5.0 哈希钉版闭包）。两家皆
  四类队列 2 类。
- 分工裁定防第二权威：excalidraw 整套官方真跑证明
  （convertToExcalidrawElements 矩形/椭圆/文本、
  serializeAsJSON+restore 往返、scene version、
  common bounds、exportToSvg jsdom、Excalidraw 组件
  出口在位）后钉版预置单出口 excalidraw_status +
  可点入口 excalidraw-check 状态-only，定版工作台留
  唯一随包界面权威、render_value.
  judged_design_system_component 留唯一设计组件判定
  权威，不作第二白板权威、不加 frontend 依赖，src
  零 excalidraw import；geopy 整套官方真跑证明
  （Point 解析/格式化、geodesic+great_circle 与随包
  geo_distance 交叉一致、units、Location、Nominatim
  只构造不联网、RateLimiter、坏坐标 fail-closed）
  后单出口 geopy_status + 入口 geopy-check，随包
  geo_distance（GeographicLib）留唯一大地线权威，
  不作第二距离权威、不发真地理编码请求。真接线/真
  地理编码服务 NOT_VERIFIED。
- 删自研 0 行（如实）：无手写白板/地理编码余面可删，
  本批只补两家整套真跑证明与单出口/入口、SBOM
  缺口（两家均未登记，excluded 组件补齐）。
- 配套同批：NOTICE/oss-registry（excalidraw+geopy
  批次33 登记）/SBOM（两家 excluded 组件缺口补齐
  regen+--check，1270→1272 组件）/守卫
  tests/test_excalidraw_geopy_batch33.py/四类队列
  （excalidraw/geopy 留2类分工登记）/tools-verify
  步（npm sha512 + pip 哈希钉版）。缓冲 upcoming
  空，批次34 google/skills+home-assistant 种子已补
  （scheduler SEED，核重复：批次1-33 各面已做、两家
  皆 2 类无登记/入口，glom/hijridate/holidays 已登记
  声明跳过）。
- 真跑：tools-verify run 53299913554 success
  @0f4043c35，excalidraw+geopy 步绿
  （excalidraw elements=3 version=6
  bounds=[10,20,380,165] svgBytes=2070；geopy
  geodesic_mi=538.39 great_circle_mi=537.0
  shipped_m=866455.4 交叉一致）；红四轮根因修绿
  （53295154809 ESM open-color.json import attribute
  缺失改钉版 esbuild 打包官方消费方式；
  53296471335 devicePixelRatio 等 jsdom globals 缺；
  53297372893 canvas getContext null 改确定性 2d
  stub；53298864614 FontFace/document.fonts stub）。
  守卫 4 passed（本机直跑，pytest 本机 OOM 如实）+
  SBOM regen/--check 绿（1270→1272 组件）。真接线/
  真地理编码服务 NOT_VERIFIED。
- 五条件：真装✓（CI 钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 技能/家居面分工（2027-01-02，SBOM赢家批次34，不销账）
- 许可证先行逐家核原文：google/skills Apache-2.0
  （google/skills 钉版 commit
  6b178b3d204f26def0ba36df99090e288b3ed469 LICENSE
  逐字 Apache License Version 2.0, January 2004，
  仓内无 NOTICE 文件如实记）、home-assistant
  Apache-2.0（home-assistant/core wheel
  licenses/LICENSE.md 逐字 Apache License Version 2.0,
  January 2004，METADATA License-Expression
  Apache-2.0，wheel sha256 6ae7df2b 哈希钉版闭包；
  文档 CC BY-NC-SA 与 Nabu Casa 云订阅绝不拿）。
  两家皆四类队列 2 类。
- 分工裁定防第二权威：google/skills 整套官方真跑
  证明（钉版 commit fetch 核 HEAD、index.json 243
  条、245 SKILL.md 分 cloud219/ads17/developers4/
  analytics2/identity2/platform-devices1、每份
  frontmatter name 与目录一致、索引文件全在位、
  9 plugin manifests 可解析、2 份未入 index 如实）
  后钉版预置单出口 google_skills_status + 可点入口
  google-skills-check 状态-only，skill_frontmatter
  留唯一 SKILL.md 前置判定权威、Jarvis 技能库留
  唯一随包技能权威，不批量导入 cloud/ads 账号面
  （connect-apps 留凭证权威），src 零 import；
  home-assistant BLOCKED 未装：精确钉版闭包带
  orjson==3.13.0 Critical CVE-2026-120506/
  GHSA-x24x-6cph-g679 无修复版，tools-verify run
  53302275160 grype --fail-on critical 红、批次34步
  跳过；按 Langflow 先例撤哈希锁、不降门不排除扫描，
  上游修复后重跑整套。单出口
  home_assistant_status + 入口 home-assistant-check，
  automation_value judged_home_automation/
  home_automation_may_run 留唯一家居自动化准入
  判定权威，不作第二家居控制台、不连真设备/账号。
  真家居接线 NOT_VERIFIED。
- 删自研 0 行（如实）：无手写技能集/家居平台余面
  可删，本批只补两家整套真跑证明与单出口/入口、
  SBOM 缺口（两家均未登记，excluded 组件补齐）。
- 配套同批：NOTICE/oss-registry（google/skills+
  home-assistant 批次34 登记）/SBOM（两家 excluded
  组件缺口补齐 regen+--check，1272→1274 组件）/守卫
  tests/test_google_skills_home_assistant_batch34.py/
  四类队列（google/skills/home-assistant 留2类分工
  登记）/tools-verify 步（钉版 commit fetch；HA 哈希锁已撤）。缓冲 upcoming 空，
  批次35 last30days+leaflet 种子已补（scheduler
  SEED，核重复：批次1-34 各面已做、两家皆 2 类无
  登记/入口，horizon/hyperframes 已有入口、
  hot-skills-fourteen 为合集条目非单仓、humanize/
  inflect/intervaltree/jaconv/jellyfish/jieba/
  jmespath/jsonpatch/langcodes 已登记声明跳过）。
- 真跑：首派 run 53302275160 failure（grype orjson
  Critical，见上）；撤锁修复 3188e9d03 后重派
  tools-verify run 53303174661 success @3188e9d03，
  批次34步绿，日志 GOOGLE_SKILLS_POC pin=6b178b3d204f
  index=243 skills=245 plugins=9 unindexed=2 +
  HA_POC blocked orjson Critical 撤锁未装。
- 五条件：google/skills 真跑✓入口✓配套✓CI✓，
  home-assistant 真装✗真跑✗阻断，不销账，送 QG。

## 研究/地图面分工（2027-01-02，SBOM赢家批次35，不销账）
- 许可证先行逐家核原文：last30days MIT
  （mvanhorn/last30days-skill 钉版 commit
  0de4243f96007bffd973bafda4424f7a43fe607f LICENSE
  逐字 MIT License Copyright (c) 2026 Matt Van
  Horn，SKILL.md version 5.1.2 license MIT）、
  leaflet BSD-2-Clause（Leaflet/Leaflet 1.9.4 npm
  tarball LICENSE 逐字 BSD 2-Clause License，
  Copyright (c) 2010-2023 Volodymyr Agafonkin、
  Copyright (c) 2010-2011 CloudMade，package.json
  license BSD-2-Clause，sha512 完整性钉版；
  OpenStreetMap 瓦片服务绝不拿）。两家皆四类队列
  2 类。
- 分工裁定防第二权威：last30days 整套官方真跑
  证明（钉版 commit fetch 核 HEAD、216 skill
  文件、147 lib 模块、18 references、frontmatter
  name/version/license、--mock --emit json
  --no-browser-cookies 离线研究跑 schema 1.4
  window 30、source_status reddit/digg ok、无凭证
  不读浏览器 cookie）后钉版预置单出口
  last30days_status + 可点入口 last30days-check
  状态-only，research_value
  judged_recent_signal_research/
  recent_signal_research_may_run 留唯一近期信号
  研究准入判定权威（engagement 只作信号不作真相、
  浏览器 cookie 拒绝、凭证源只走 owner 批准
  API），不批量导入技能、不登录源站
  （connect-apps 留凭证权威），src 零 import；
  leaflet 整套官方真跑证明（jsdom map
  setView/center/zoom、marker+popup、GeoJSON 2
  layers+bounds、latLngBounds contains/center、
  EPSG3857 project、distanceTo 1112m、tileLayer
  URL 模板只构造不拉瓦片、map remove）后钉版
  预置单出口 leaflet_status + 入口 leaflet-check，
  定版工作台留唯一随包界面权威、geojson_summary
  留唯一 GeoJSON 判定权威、geo_distance
  （GeographicLib）留唯一大地线权威，不加
  frontend 依赖、不作第二地图权威。真源站/真
  地图瓦片接线 NOT_VERIFIED。
- 删自研 0 行（如实）：无手写近期研究/地图余面
  可删，本批只补两家整套真跑证明与单出口/入口、
  SBOM 缺口（两家均未登记，excluded 组件补齐）。
- 配套同批：NOTICE/oss-registry（last30days+
  leaflet 批次35 登记）/SBOM（两家 excluded
  组件缺口补齐 regen+--check，1274→1276 组件）/守卫
  tests/test_last30days_leaflet_batch35.py/
  四类队列（last30days/leaflet 留2类分工
  登记）/tools-verify 步（钉版 commit fetch +
  npm sha512 钉版）。缓冲 upcoming 空，
  批次36 loguru+mermaid 种子已补（scheduler
  SEED，核重复：批次1-35 各面已做、两家皆 2 类无
  登记/入口，lz4/msgpack/narwhals/natsort/
  networkx 已登记声明跳过）。
- 真跑：本地 POC 绿（LAST30DAYS_POC pin=
  0de4243f9600 files=216 lib=147 refs=18
  mock=complete + LEAFLET_POC version=1.9.4
  geojson=2 dist=1112）；推恢复分支 ddd8db880 后
  tools-verify run 53305770070 success @ddd8db880，
  批次35步绿，日志 LAST30DAYS_POC pin=0de4243f9600
  files=216 lib=147 refs=18 mock=complete +
  LEAFLET_POC version=1.9.4 center=51.505,-0.09
  zoom=13 geojson=2 dist=1112 + BATCH35_POC_OK。
  守卫 4 passed（本机直跑，pytest 本机 OOM 如实）+
  SBOM regen/--check 绿（1274→1276 组件）。真源站/
  真地图瓦片接线 NOT_VERIFIED。
- 五条件：真装✓（CI 钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 日志/图示面分工（2027-01-02，SBOM赢家批次36，不销账）
- 许可证先行逐家核原文：loguru MIT
  （Delgan/loguru 0.8.0 wheel licenses/LICENSE 逐字
  MIT License Copyright (c) 2017，wheel sha256
  e0fba09d6f76ba2d 钉版）、mermaid MIT
  （mermaid-js/mermaid 13.0.0 npm tarball LICENSE
  逐字 The MIT License (MIT) Copyright (c) 2014 -
  2026 Knut Sveidqvist，package.json license MIT，
  sha512 完整性钉版；托管 Mermaid Chart 绝不拿）。
  两家皆四类队列 2 类，种子查重复：批次1-35 各面
  已做、两家皆无登记/入口，lz4/msgpack/narwhals/
  natsort/networkx 已登记声明跳过。
- 分工裁定防第二权威：loguru 整套官方真跑证明
  （哈希核验 wheel 装入临时 target、serialize JSON
  sink、bind extra、level 过滤、file rotation +
  retention、exception 捕获）后钉版预置单出口
  loguru_status + 可点入口 loguru-check 状态-only，
  structlog 留唯一结构化日志权威、log_value 留
  唯一残余日志形状判定权威，不作第二日志门面，
  src 零 import；mermaid 整套官方真跑证明（jsdom
  initialize strict、parse flowchart-v2 + sequence、
  detectType、render SVG 含 Start/End 标签与
  data-mermaid-version、坏图 parse 拒绝）后钉版
  预置单出口 mermaid_status + 入口 mermaid-check，
  定版工作台留唯一随包界面权威、render_value 留
  唯一设计组件判定权威，不加 frontend 依赖、
  不作第二图示权威。真日志/真图示接线
  NOT_VERIFIED。
- 删自研 0 行（如实）：无手写日志门面/图示余面
  可删，本批只补两家整套真跑证明与单出口/入口、
  SBOM 缺口（两家均未登记，excluded 组件补齐）。
- 配套同批：NOTICE/oss-registry（loguru+mermaid
  批次36 登记）/SBOM（两家 excluded 组件缺口补齐
  regen+--check，1276→1278 组件）/守卫
  tests/test_loguru_mermaid_batch36.py/四类队列
  （loguru/mermaid 留2类分工登记）/tools-verify 步
  （wheel sha256 + npm sha512 钉版）。缓冲 upcoming
  空，批次37 miniskydive+obsidian-skills 种子已补
  （scheduler SEED，核重复：批次1-36 各面已做、
  两家皆 2 类无登记/入口，parse/pathvalidate/pint
  已登记声明、ortools 批次24 已做，跳过）。
- 真跑：本地 POC 绿（LOGURU_POC version=0.8.0
  serialize=2 rotation_files=3 exception=caught +
  MERMAID_POC version=13.0.0 flowchart=flowchart-v2
  sequence=sequence svg=1913 invalid=rejected +
  BATCH36_POC_OK）；推恢复分支 70e6a2e72 后
  tools-verify run 53308514319 success @70e6a2e72，
  批次36步绿，日志同上三行。守卫直跑 8 passed
  （本机 pytest OOM 如实）+ SBOM regen/--check 绿
  （1276→1278 组件）。真日志/真图示接线
  NOT_VERIFIED。
- 五条件：真装✓（CI 钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态另计）。
  不销账，送 QG。

## 桌面代理/笔记技能面分工（2027-01-02，SBOM赢家批次37，不销账）
- 许可证先行逐家核原文：miniskydive Apache-2.0
  （MiG-NJU/MiniSkydive 钉版 commit
  d1420dc022ccee2074，LICENSE 逐字 Apache License
  Version 2.0 January 2004，pyproject skydive-agent
  0.2.1）、obsidian-skills MIT
  （obsidianmd/obsidian-skills 钉版 commit
  43d0e1faa2c671b07264，LICENSE 逐字 MIT License
  Copyright (c) 2026 Steph Ango (@kepano)，plugin
  obsidian 1.2.4；专有 Obsidian app 与付费
  Sync/Publish headless 绝不拿）。两家皆四类队列
  2 类，种子查重复：批次1-36 各面已做、两家仅有
  2026-12-29 审计判定（screen_value 发帧门 /
  note_value vault 准入已落地）、无登记/入口，
  parse/pathvalidate/pint 已登记声明跳过。
- 分工裁定防第二权威：miniskydive 整套官方真跑
  证明（钉版 fetch 306 文件、36 src 模块 AST
  编译、官方 action parser 只解析不执行
  wait/click/drag/流式行解析）后钉版预置单出口
  miniskydive_status + 可点入口 miniskydive-check
  状态-only，screen_value 留唯一发帧判定权威、
  审批门留唯一执行权威，无审批快模式逐行执行
  绝不拿，src 零 import；obsidian-skills 整套
  官方真跑证明（钉版 fetch 30 文件、7 技能
  frontmatter name 与目录一致、plugin/marketplace
  manifests 解析、不碰 vault）后单出口
  obsidian_skills_status + 入口
  obsidian-skills-check，note_value 留唯一 vault
  写入准入权威、技能目录留唯一随包技能权威，
  不批量导入技能。真桌面/真 vault 接线
  NOT_VERIFIED。
- 删自研 0 行（如实）：审计判定面已是唯一权威，
  无手写余面可删，本批只补两家整套真跑证明与
  单出口/入口、SBOM 缺口（两家均未登记，excluded
  组件补齐）。
- 配套同批：NOTICE/oss-registry（miniskydive+
  obsidian-skills 批次37 登记）/SBOM（两家
  excluded 组件缺口补齐 regen+--check）/守卫
  tests/test_miniskydive_obsidian_skills_batch37.py/
  四类队列（miniskydive/obsidian-skills 留2类分工
  登记）/tools-verify 步（双钉版 commit fetch）。
  缓冲 upcoming 空，批次38 open-code-review+
  pansalegrand 种子已补（scheduler SEED，核重复：
  批次1-37 各面已做、两家皆 2 类无登记/入口，
  parse/pathvalidate/pint 已登记声明，跳过）。
- 真跑：本地不跑上游桌面代理代码，POC 在
  Actions 干净环境执行；推恢复分支 5866f2a36 后
  tools-verify run 53310549160 success @5866f2a36，
  批次37步绿，日志 MINISKYDIVE_POC
  pin=d1420dc022cc files=306 src=36 tests=53
  parser=ok verbs=click,wait +
  OBSIDIAN_SKILLS_POC pin=43d0e1faa2c6 files=30
  skills=7 plugin=1.2.4 + BATCH37_POC_OK。守卫
  直跑 4 passed + SBOM regen/--check 绿
  （1278→1280 组件）。真桌面/真 vault 接线
  NOT_VERIFIED。
- 五条件：真装✓（CI 钉版真装）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态
  另计）。不销账，送 QG。

## 代码审查/桌面副驾面分工（2027-01-02，SBOM赢家批次38，不销账）
- 许可证先行逐家核原文：open-code-review Apache-2.0
  （alibaba/open-code-review v1.15.7 钉版 commit
  1781368811e4f3f99，LICENSE 逐字 Apache License
  Version 2.0 January 2004，package.json
  @alibaba-group/open-code-review license
  Apache-2.0）、pansalegrand Apache-2.0
  （PansaLegrand/open-source-skydive 0.7.3-dev.14
  钉版 commit 13652944c9f6f952f，LICENSE 逐字
  Apache License Version 2.0 January 2004 + NOTICE
  Copyright 2026 Open Source Skydive contributors）。
  两家皆四类队列 2 类，种子查重复：批次1-37 各面
  已做、两家仅有 2026-12-29 审计判定（agent_value
  审查准入已落地、单次许可判定已删不复活）、无
  登记/入口，parse/pathvalidate/pint 已登记声明
  跳过。
- 分工裁定防第二权威：open-code-review 整套官方
  真跑证明（钉版 fetch 1530 文件、658 Go 文件、
  409 Go 测试、2 技能 frontmatter、官方 Node
  launcher/version 测试 pass）后钉版预置单出口
  open_code_review_status + 可点入口
  open-code-review-check 状态-only，agent_value
  judged_code_review_run 留唯一审查准入权威、
  审批门留唯一对外权威，仓库自带规则绝不信任、
  自动外发评论绝不拿，无 LLM/无审查/无 diff
  外发，src 零 import；pansalegrand 整套官方
  真跑证明（钉版 fetch 462 文件、220 Rust
  文件、3 crates、官方 Node gate/align 测试
  17 pass、无桌面动作）后单出口
  pansalegrand_status + 入口 pansalegrand-check，
  审批门留唯一执行权威、screen_value/interrupt
  留唯一发帧/打断判定权威，无审批常规动作直跑
  与未签名开发预览分发绝不拿。真审查/真桌面
  接线 NOT_VERIFIED。
- 删自研 0 行（如实）：审计判定面已是唯一权威，
  无手写余面可删，本批只补两家整套真跑证明与
  单出口/入口、SBOM 缺口（两家均未登记，excluded
  组件补齐）。
- 配套同批：NOTICE/oss-registry（open-code-review+
  pansalegrand 批次38 登记）/SBOM（两家 excluded
  组件缺口补齐 regen+--check，1280→1282 组件）/
  守卫 tests/test_open_code_review_pansalegrand_batch38.py/
  四类队列（open-code-review/pansalegrand 留2类分工
  登记）/tools-verify 步（双钉版 commit fetch）。
  缓冲 upcoming 空，批次39 pendulum+pyinstrument
  种子已补（scheduler SEED，核重复：批次1-38
  各面已做、两家皆 2 类无登记/入口，parse/
  pathvalidate/phonenumbers/pint/py3langid/
  pycryptodome/pygments 已登记声明，跳过）。
- 真跑：本地 POC 绿（OPEN_CODE_REVIEW_POC
  pin=1781368811e4 files=1530 go=658 go_tests=409
  skills=2 node_tests=pass2 + PANSALEGRAND_POC
  pin=13652944c9f6 files=462 rs=220 crates=3
  node_tests=pass17 + BATCH38_POC_OK）；推恢复分支
  b9888621f 后 tools-verify run 53312878466 success
  @b9888621f，批次38步绿，日志同上三行。守卫直跑
  12 passed（批次38+SBOM面+批次37，--noconftest）
  + SBOM regen/--check 绿（1280→1282 组件）。
  真审查/真桌面接线 NOT_VERIFIED。
- 五条件：真装✓（CI 钉版 fetch）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态
  另计）。不销账，送 QG。

## 时间/剖析面分工（2027-01-02，SBOM赢家批次39，不销账）
- 许可证先行逐家核原文：pendulum MIT
  （sdispater/pendulum 3.3.0，wheel licenses/LICENSE
  逐字 Copyright (c) 2015 Sebastien Eustace +
  Permission is hereby granted，cp312 manylinux
  x86_64 wheel sha256 73d4e6cd 钉版）、pyinstrument
  BSD-3-Clause（joerick/pyinstrument 5.1.4，wheel
  licenses/LICENSE 逐字 Copyright (c) 2014-2020,
  Joe Rickerby and contributors + redistribution
  条款，cp312 manylinux x86_64 wheel sha256
  28adc576 钉版）。两家皆四类队列 2 类，种子查
  重复：批次1-38 各面已做、两家无登记/入口，
  parse/pathvalidate/phonenumbers/pint/py3langid/
  pycryptodome/pygments 已登记声明跳过。
- 分工裁定防第二权威：pendulum 整套官方真跑证明
  （哈希核验装入、America/Tijuana 时区构造转
  UTC、ISO parse、duration/diff 算术、format、
  坏日期 parse 拒绝）后钉版预置单出口
  pendulum_status + 可点入口 pendulum-check
  状态-only，date_parse/iso_time（python-dateutil）
  留唯一日期/ISO 解析权威，不作第二日期时间
  权威，src 零 import；pyinstrument 整套官方真跑
  证明（哈希核验装入、Profiler busy 函数
  start/stop、text 报告含 busy 与 Samples、HTML
  报告渲染）后单出口 pyinstrument_status + 入口
  pyinstrument-check，随包性能/可观测门留唯一
  性能判定权威，不剖析随包代码路径。真日期
  时间/真剖析接线 NOT_VERIFIED。
- 删自研 0 行（如实）：解析/性能判定面已是唯一
  权威，无手写余面可删，本批只补两家整套真跑
  证明与单出口/入口、SBOM 缺口（两家均未登记，
  excluded 组件补齐）。
- 配套同批：NOTICE/oss-registry（pendulum+
  pyinstrument 批次39 登记）/SBOM（两家 excluded
  组件缺口补齐 regen+--check）/守卫
  tests/test_pendulum_pyinstrument_batch39.py/
  四类队列（pendulum/pyinstrument 留2类分工
  登记）/tools-verify 步（双 wheel sha256 钉版）。
  缓冲 upcoming 空，批次40 textual+watchdog
  种子已补（scheduler SEED，核重复：批次1-39
  各面已做、两家皆 2 类无登记/入口，pymongo/
  pypinyin/python-barcode/python-ulid/pytimeparse2/
  rapidfuzz/ruamel-yaml/send2trash/python-slugify/
  python-snappy 已登记声明，跳过）。
- 真跑：本地 POC 绿（PENDULUM_POC version=3.3.0
  tz=America/Tijuana->UTC parse=iso duration_h=51
  diff_d=2 invalid=rejected + PYINSTRUMENT_POC
  version=5.1.4 profile=busy + BATCH39_POC_OK）；
  tools-verify run 53314800553 success @ea485ee09
  （批次39步绿，日志 PENDULUM_POC/PYINSTRUMENT_POC/
  BATCH39_POC_OK）+ SBOM regen/--check 绿
  （1282→1284 组件）。真日期时间/真剖析接线
  NOT_VERIFIED。
- 五条件：真装✓（wheel 哈希钉版）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态
  另计）。不销账，送 QG。

## TUI/文件监视面分工（2027-01-02，SBOM赢家批次40，不销账）
- 许可证先行逐家核原文：textual MIT
  （Textualize/textual 8.2.8，wheel licenses/LICENSE
  逐字 MIT License Copyright (c) 2021 Will McGugan +
  Permission is hereby granted，py3 wheel sha256
  267375fd 钉版）、watchdog Apache-2.0
  （gorakhargosh/watchdog 7.1.1，wheel
  licenses/LICENSE 逐字 Apache License Version 2.0,
  January 2004 + licenses/COPYING Copyright
  2018-2026 Mickael Schoentgen & contributors，
  manylinux2014 x86_64 wheel sha256 3bc20dfa 钉版）。
  两家皆四类队列 2 类，种子查重复：批次1-39 各面
  已做、两家无登记/入口，pymongo/pypinyin/
  python-barcode/python-ulid/pytimeparse2/rapidfuzz/
  ruamel-yaml/send2trash/python-slugify/python-snappy
  已登记声明跳过。
- 分工裁定防第二权威：textual 整套官方真跑证明
  （哈希核验装入、无头 App compose Label+Button、
  run_test pilot click、count/label 更新）后钉版
  预置单出口 textual_status + 可点入口
  textual-check 状态-only，定版工作台留唯一随包
  界面权威、terminal_value 留唯一终端判定权威，
  不作第二 TUI/UI 权威，src 零 import；watchdog
  整套官方真跑证明（哈希核验装入、PollingObserver
  schedule/start、临时文件 created+modified 事件、
  stop/join 干净）后单出口 watchdog_status + 入口
  watchdog-check，watch_value 留唯一 watchdog/监视
  形状判定权威、预览 adaptive-poll watchdog 留唯一
  随包空闲监视权威，不监视随包路径。真 TUI/真
  文件监视接线 NOT_VERIFIED。
- 删自研 0 行（如实）：界面/终端/监视判定面已是
  唯一权威，无手写余面可删，本批只补两家整套真跑
  证明与单出口/入口、SBOM 缺口（两家均未登记，
  excluded 组件补齐）。
- 配套同批：NOTICE/oss-registry（textual+watchdog
  批次40 登记）/SBOM（两家 excluded 组件缺口补齐
  regen+--check）/守卫
  tests/test_textual_watchdog_batch40.py/四类队列
  （textual/watchdog 留2类分工登记）/tools-verify 步
  （双 wheel sha256 钉版）。缓冲 upcoming 空，
  批次41 xmltodict+stitch-skills 种子已补
  （scheduler SEED，核重复：批次1-40 各面已做、
  两家皆 2 类无登记/入口，thinkflowlab/tinycss2/
  tldextract/tqdm/uniseg/uptime-kuma/utm/webcolors/
  xxhash/zstandard 已登记声明或重型延后、superset
  重型延后，本批跳过）。
- 真跑：本地 POC 绿（TEXTUAL_POC version=8.2.8
  app=counter click=inc count=1 + WATCHDOG_POC
  version=7.1.1 observer=polling created=a.txt
  modified=a.txt + BATCH40_POC_OK）；tools-verify
  run 53317170016 success @1c4c33c90（批次40步绿，
  日志 TEXTUAL_POC/WATCHDOG_POC/BATCH40_POC_OK）+
  SBOM regen/--check 绿（1284→1286 组件）。真 TUI/
  真文件监视接线 NOT_VERIFIED。
- 五条件：真装✓（wheel 哈希钉版）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态
  另计）。不销账，送 QG。

## XML字典/设计技能面分工（2027-01-02，SBOM赢家批次41，不销账）
- 许可证先行逐家核原文：xmltodict MIT
  （martinblech/xmltodict 1.1.1，wheel
  licenses/LICENSE 逐字 Copyright (C) 2012 Martin
  Blech and individual contributors + Permission is
  hereby granted, free of charge，py3 wheel sha256
  6bf5d7f7 钉版）、stitch-skills Apache-2.0
  （google-labs-code/stitch-skills 插件 1.0.0，钉版
  commit 5f0a59a4b58fd4e1，LICENSE 逐字 Apache
  License Version 2.0, January 2004）。两家皆四类
  队列 2 类，种子查重复：批次1-40 各面已做、两家
  无登记/入口，thinkflowlab/tinycss2/tldextract/
  tqdm/uniseg/uptime-kuma/utm/webcolors/xxhash/
  zstandard 已登记声明或重型延后、superset 重型
  延后，本批跳过。
- 分工裁定防第二权威：xmltodict 整套官方真跑证明
  （哈希核验装入、parse 属性/重复元素、unparse
  round-trip、force_list、畸形 XML 拒绝）后钉版
  预置单出口 xmltodict_status + 可点入口
  xmltodict-check 状态-only，xml_parse（硬化
  lxml）留唯一随包 XML 解析权威，不作第二 XML
  权威，src 零 import；stitch-skills 整套官方真跑
  证明（钉版 fetch 111 文件、16 技能 frontmatter、
  3 插件 manifests、marketplace manifest）后单
  出口 stitch_skills_status + 入口
  stitch-skills-check，Jarvis 技能目录留唯一随包
  技能权威、审批门留唯一对外/执行权威，托管
  Stitch MCP 服务与 API Key 绝不拿、不批量导入
  技能。真 XML 字典/真设计技能接线 NOT_VERIFIED。
- 删自研 0 行（如实）：XML 解析/技能目录判定面已是
  唯一权威，无手写余面可删，本批只补两家整套真跑
  证明与单出口/入口、SBOM 缺口（两家均未登记，
  excluded 组件补齐）。
- 配套同批：NOTICE/oss-registry（xmltodict+
  stitch-skills 批次41 登记）/SBOM（两家 excluded
  组件缺口补齐 regen+--check）/守卫
  tests/test_xmltodict_stitch_skills_batch41.py/
  四类队列（xmltodict/stitch-skills 留2类分工
  登记）/tools-verify 步（wheel sha256+钉版
  commit）。缓冲 upcoming 空，批次42
  security-audit-skill+uptime-kuma 种子已补
  （scheduler SEED，核重复：批次1-41 各面已做、
  两家皆 2 类无登记/入口，superset 重型延后、
  hot-skills-fourteen 合集条目非单仓、
  thinkflowlab 身份未核实，本批跳过）。
- 真跑：本地 POC 绿（XMLTODICT_POC version=1.1.1
  parse=ok attr=@id items=2 unparse=roundtrip
  force_list=ok malformed=rejected +
  STITCH_SKILLS_POC pin=5f0a59a4b58f files=111
  skills=16 plugins=3 version=1.0.0 +
  BATCH41_POC_OK）；tools-verify
  run 53319296687 success @929872904（批次41步绿，
  日志 XMLTODICT_POC/STITCH_SKILLS_POC/
  BATCH41_POC_OK）+ SBOM regen/--check 绿
  （1286→1288 组件）。真 XML 字典/真设计技能接线
  NOT_VERIFIED。
- 五条件：真装✓（wheel 哈希/钉版 commit）真跑✓
  （POC 面）入口✓ 配套✓ CI✓（本 workflow 绿，整仓
  终态另计）。不销账，送 QG。

## 安全审计/可用性监控面分工（2027-01-02，SBOM赢家批次42，不销账）
- 许可证先行逐家核原文：security-audit-skill MIT
  （cloudflare/security-audit-skill 钉版 commit
  ff8913ca900023b4，LICENSE 逐字 MIT License +
  Copyright (c) 2025-2026 Cloudflare, Inc. +
  Permission is hereby granted, free of charge）、
  uptime-kuma MIT（louislam/uptime-kuma 2.5.14 钉版
  commit 5cd15a390ba4d13e，LICENSE 逐字 MIT License
  + Copyright (c) 2021 Louis Lam + Permission is
  hereby granted, free of charge）。两家皆四类队列
  2 类，种子查重复：批次1-41 各面已做、两家无
  登记/入口（security-audit 同钉版 doc-only 抽取已
  在技能目录，非整套 POC/登记，不重复抽取），
  superset 重型延后、hot-skills-fourteen 合集条目
  非单仓、thinkflowlab 身份未核实，本批跳过。
- 分工裁定防第二权威：security-audit-skill 整套
  官方真跑证明（钉版 fetch 637 文件、85 技能文件、
  SKILL.md frontmatter、官方 validator 测试 144
  pass）后钉版预置单出口
  security_audit_skill_status + 可点入口
  security-audit-skill-check 状态-only，技能目录留
  唯一随包技能权威、security_evidence_value 留
  唯一证据形状权威、审批门留唯一对外/执行权威，
  不跑审计/不调模型/不活体利用，src 零 import；
  uptime-kuma 整套官方真跑证明（钉版 fetch 805
  文件、109 通知 provider、官方 monitor-conditions
  测试 21 pass）后单出口 uptime_kuma_status +
  入口 uptime-kuma-check，monitor_value/
  health_value 留唯一随包监控/健康判定权威、
  审批门留唯一对外权威，不启服务器/不建监控/
  不发通知。真安全审计/真可用性监控接线
  NOT_VERIFIED。
- 删自研 0 行（如实）：技能目录/证据形状/监控
  健康判定面已是唯一权威，无手写余面可删，本批
  只补两家整套真跑证明与单出口/入口、SBOM 缺口
  （两家均未登记，excluded 组件补齐）。
- 配套同批：NOTICE/oss-registry
  （security-audit-skill+uptime-kuma 批次42
  登记）/SBOM（两家 excluded 组件缺口补齐
  regen+--check）/守卫
  tests/test_security_audit_uptime_kuma_batch42.py/
  四类队列（security-audit-skill/uptime-kuma 留2类
  分工登记）/tools-verify 步（钉版 commit×2）。
  缓冲 upcoming 空，批次43 utm+webcolors 种子已补
  （scheduler SEED，核重复：批次1-42 各面已做、
  两家皆 2 类已登记声明无整套 POC/入口，superset
  重型延后、thinkflowlab 身份未核实，本批跳过）。
- 真跑：本地 POC 绿（SECURITY_AUDIT_POC
  pin=ff8913ca9000 files=637 skill_files=85
  official_tests=144 pass + UPTIME_KUMA_POC
  pin=5cd15a390ba4 version=2.5.14 files=805
  notification_providers=109 official_tests=21
  pass + BATCH42_POC_OK）；tools-verify
  run 53321496603 success @87add6180（批次42步绿，
  日志 SECURITY_AUDIT_POC/UPTIME_KUMA_POC/
  BATCH42_POC_OK）+ SBOM regen/--check 绿
  （1288→1290 组件）。真安全审计/真可用性监控
  接线 NOT_VERIFIED。
- 五条件：真装✓（钉版 commit）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态
  另计）。不销账，送 QG。

## 地理/颜色面分工（2027-01-02，SBOM赢家批次43，不销账）
- 许可证先行逐家核原文：utm 0.9.0 MIT（wheel
  licenses/LICENSE 逐字 MIT License + Copyright (c)
  2012-2017 Tobias Bieniek + Permission is hereby
  granted, free of charge，py3 wheel sha256
  76759228 钉版，与 requirements 锁同哈希）、
  webcolors 26.12.1 BSD-3-Clause（wheel
  licenses/LICENSE 逐字 Copyright (c) James Bennett,
  and contributors. + Redistribution and use in
  source and binary forms，py3 wheel sha256
  ebe6cfbd 钉版）。两家皆四类队列 2 类，种子查
  重复：批次1-42 各面已做、两家已 declared
  registry used=yes 且随包（utm_convert/css_color
  单出口、utm-convert/css-color 入口、SBOM required
  组件、NOTICE 在册），缺整套官方 POC 与 status
  入口，本批只补缺口不重复登记；superset 重型
  延后、thinkflowlab 身份未核实，本批跳过。
- 分工裁定防第二权威：utm 整套官方真跑证明
  （哈希装入、51R/56H、round-trip、zone helpers、
  越界拒绝）后单出口 utm_status + 可点入口
  utm-check 状态-only，status 出口零 import，
  utm_convert 唯一 src 导入者且唯一随包 UTM 转换
  权威、geo_distance（GeographicLib）唯一大地线
  权威；webcolors 整套官方真跑证明（哈希装入、
  name/hex/RGB/percent、CSS4 names 148、未知拒绝）
  后单出口 webcolors_status + 入口
  webcolors-check，css_color 唯一 src 导入者且唯一
  随包 CSS 颜色权威、css_parse（tinycss2）唯一
  样式表解析权威、render_value 唯一渲染判定权威，
  HTML5 legacy 猜色不作权威。
- 删自研 0 行（如实）：两面已是成熟库单出口，
  无手写余面可删；本批只补整套真跑证明与
  status 单出口/入口。SBOM 两家已 required 在册，
  不重复造 excluded 组件（守卫钉死各恰一组件）。
- 配套同批：NOTICE（既有 utm/webcolors 段补批次
  43）/oss-registry（既有两条 action 补批次43
  分工）/SBOM（regen+--check 核既有组件）/守卫
  tests/test_utm_webcolors_batch43.py/四类队列
  （utm/webcolors 留2类分工登记）/tools-verify 步
  （wheel 哈希钉版×2）。缓冲 upcoming 空，批次44
  xxhash+zstandard 种子已补（scheduler SEED，核
  重复：批次1-43 各面已做、两家皆 2 类已登记
  声明无整套 POC/status，superset 重型延后、
  thinkflowlab 身份未核实，本批跳过）。
- 真跑：本地 POC 绿（UTM_POC version=0.9.0
  zone=51R south=56H roundtrip=ok + WEBCOLORS_POC
  version=26.12.1 css4_names=148 + BATCH43_POC_OK）；
  tools-verify run 53323383623 success @7d972fa47
  （批次43步绿，日志 UTM_POC/WEBCOLORS_POC/
  BATCH43_POC_OK）+ SBOM --check 绿（1290 组件
  不变，两家既有 required 各恰一、无重复）。
- 五条件：真装✓（wheel 哈希）真跑✓（POC 面）
  入口✓ 配套✓ CI✓（本 workflow 绿，整仓终态
  另计）。不销账，送 QG。
