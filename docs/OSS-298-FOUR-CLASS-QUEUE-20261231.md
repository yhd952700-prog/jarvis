# 298家四类装载队列（2026-12-31 Hughes追加：没有重复的也可以装）

唯一台账 docs/OSS-UNIQUE-LEDGER-20261231.md 的298家逐家分四类，互斥、合计298，脚本断言。
逐面换开源队列以本表为准：1类先装，2类逐家核许可证+真用得上+真跑后装，3类不装，4类找替代/学设计。
装=五条件全过才销账（真装/真跑/前端入口/配套同批/推恢复分支CI绿），本表只是队列不是已装数。

## 1 赢家优先装（含二选一候选，真跑定一后落选转第3类）：62家

altair, authentik, biome, cdp-use, chartjs, chrome-devtools-mcp, context7, crawl4ai, docling, duckdb, ecc, echarts, esbuild, faststream, funasr, github-mcp, gitleaks, google-workspace-cli, graphify, graphiti, gstack, hindsight, infisical, kafka-python, keycloak, langfuse, langgraph, litellm, livekit-agents, llama.cpp, markitdown, mattpocock-skills, mem0, minio, nats-py, netbird, ollama, opik, oxc, pika, pipecat, playwright-mcp, polars, ponytail, prometheus, promptfoo, qdrant, r3f, rclone, restic, rolldown, ruff, scrapling, sherpa-onnx, tauri, temporal, threejs, trivy, ty, uv, vite, whisper-cpp

## 2 功能不重复、真用得上也装（Hughes追加；装前逐家核许可证+真跑，不核不装）：104家

a2ui, ag-ui, aiofiles, anarlog, argon2-cffi, assistant-ui, astral, astryx, babel, base58, brotli, caddy, caveman, cbor2, cloudflare/security-audit-skill, conductor, cron-descriptor, cua, deepdiff, distro, dnspython, e2b, emoji, excalidraw, faker, fast-depends, filetype, flashtext, fonttools, ftfy, geographiclib, geopy, glom, google/skills, hijridate, holidays, home-assistant, horizon, hot-skills-fourteen, humanize, hyperframes, inflect, intervaltree, jaconv, jellyfish, jieba, jmespath, jsonpatch, langcodes, last30days, leaflet, loguru, lz4, mermaid, miniskydive, msgpack, narwhals, natsort, networkx, obsidian-skills, open-code-review, or-tools, pansalegrand, parse, pathvalidate, pendulum, phonenumbers, pint, py3langid, pycryptodome, pygments, pyinstrument, pymongo, pypinyin, python-barcode, python-ulid, pytimeparse, rapidfuzz, ruamel.yaml, send2trash, slugify, snappy, snowballstemmer, sortedcontainers, spec-kit, sqids, sqlparse, stitch-skills, striprtf, superset, tabulate, textual, thinkflowlab, tinycss2, tldextract, tqdm, uniseg, uptime-kuma, utm, watchdog, webcolors, xmltodict, xxhash, zstandard

## 3 功能重复落选不装（只学设计/抽零件）：111家

agent-browser, agent-reach, agent-s, agent-zero, agentscope, agno, airflow, antigravity, anythingllm, babylon, botark, browser-use, cc-switch, celery, chainlit, chroma, claude-code, claude-mem, codebase-memory, codegraph, codex, codync, cognee, copilotkit, corsair, crewai, d3, deepagents, deepeval, deepseek-harness, deno, dify, ds-bot, dsh-im, easyocr, ego-lite, electron, faiss, flutter, freefall, godot, goose, grok-bot, haystack, hermes, huginn, jan, kestra, lancedb, langbot, librechat, llamaindex, lobehub, lucene, mastra, matplotlib, mempalace, milvus, msgspec, muse, node-red, nuphos, obscura, omniroute, open-webui, openai-agents, openbot, openclaw, opencli, opencode, openhands, openmausbot, opensearch, openworker, orca, paddleocr, paperclip, pgvector, playcanvas, plotly, posthog, ragflow, rakazo, rea, react-native, rocketchat, ruflo, schedule, scikit-learn, selenium, shapely, solr, stagehand, suparagent, surya, t3code, taskiq, tesseract, umami, umi-ocr, understand-anything, unstructured, vercel-ai-sdk, vespa, vllm, wails, weaviate, wechat-bot, xerj, xiaozhi-esp32, zulip

## 4 受限找替代/学设计（不拿代码，问授权最后）：21家

bun, cherry-studio, comfyui, companyos, context-mode, dramatiq, dsh-go, elasticsearch, firecrawl, gitnexus, karpathy-skills, lightpanda, meilisearch, mineru, openviking, phoenix, rtk, skyvern, syncthing, typesense, world-monitor

口径：2类含巡逻真装小库与功能面不重复者；未知/待核家装前先核许可证与贴合，核不过转3/4类并登记，不报假数。

## 补扫扩账（2026-12-31，详见 OSS-补扫漏家-20261231.md）

外部新漏148家（1类30/2类40/3类46/4类32）+ 已声明未入台账268包名，台账扩为714条；
许可证允许直接入装载队列整套用，受限32家找替代/学设计；锁内传递191家只登记。

## 矛盾雷裁定（2027-01-01，SBOM配套线，714台账逐条裁定）

补扫登记四雷逐条实查裁定，合计仍298、互斥不变，守卫 tests/test_sbom_contradiction_mines.py 钉死：
- opik 3类→1类：Apache-2.0 已装且为 LLM 评估本地启发式指标唯一权威（src/evaluation/llm_eval.py，遥测硬关、无服务端）；promptfoo 是断言套件面，不同面不重复。
- cua 4类→2类：trycua/cua 实为 MIT 非受限；cua-computer 可选 extra，单出口 cua_status 从不 import computer。
- posthog 留3类：从不作权威、src 零 import；仅 cua-core/graphiti-core/mem0ai 传递依赖入锁，删须先删父包，登记传递-only。
- openclaw 留3类：MIT 零件适配已 NOTICE 归属 + shipped:false 状态预置，不作第二网关权威。
- deepeval 1类→3类（2027-01-01 批次10）：面5选一落选 promptfoo 0.128.0 MIT 唯一断言权威；deepeval Apache-2.0 指标面与 opik 本地启发式指标+promptfoo llm-rubric 重叠、无独立面，judge 默认/posthog/云默认三条落选，预置模块与 deepeval-check 入口已删，不装第二权威。
- codegraph 1类→3类（2027-01-01 批次11）：代码图谱选一落选 graphify（已是唯一 Space 隔离权威、发行锁随包、网关 API 在位）；@colbymchenry/codegraph 1.6.7 MIT（package.json 声明，npm 包内无 LICENSE 文件）整套官方真跑夹具通过（init/status/callers），但遥测默认开、平台二进制 optional 依赖、daemon/watcher 与自动接线面不作第二权威；无预置/入口可删，零删除诚实。context7 留1类：@upstash/context7-mcp 4.9.22 MIT 钉版预置+context7-check 入口 probe 真启官方 MCP。
- graphiti/hindsight 留1类分工（2027-01-01 批次12）：记忆面三赢家分工——mem0 抽取/召回、graphiti-core[relate] 1.0.1 Apache-2.0 时序事实图谱（kernels/memory 唯一权威下，graphiti-check 入口隔离真跑）、hindsight-client 1.4.1 MIT 仅客户端默认关（服务端整套记忆系统不装防第二真相，hindsight-check 只探自配服务器 /version）；删自研 0 行诚实（SemanticMemoryNetwork 早删），真模型/真服务器 NOT_VERIFIED，不销账送 QG。
- altair/cdp-use 留1类分工（2027-01-01 批次13）：altair 6.4.0 BSD-3-Clause（wheel LICENSE 逐字，Copyright (c) 2015-2025 Vega-Altair Developers）只作声明式 Vega-Lite 图表规格唯一权威，ECharts 工具图表 SSR 渲染（面6）、uPlot 设置用量岛不变，chart.js 面6落选不装第二权威；cdp-use 1.4.5 MIT（wheel LICENSE 逐字，Copyright (c) 2024 Browser Use）只作离线 CDP 协议知识唯一权威，Playwright 唯一浏览器引擎、chrome-devtools-mcp MCP 预置（面4）不变，browser-use 全栈 stealth 不拿，产品单出口永不连浏览器。单出口 chart_spec/cdp_protocol + 可点入口 chart-spec/cdp-method-check，整套官方用法 Actions POC（altair layer/transform、CDPClient send/register/event 对本地线格式 stub），真 Chrome NOT_VERIFIED，删自研 0 行诚实，不销账送 QG。
- ruff/ty 留1类分工（2027-01-01 批次14）：ruff 0.17.4 MIT（wheel LICENSE 逐字，Copyright (c) 2022 Charles Marsh；uv.lock dev 钉版，预置注记新版 0.17.8 tarball）只作 Python lint/format 唯一权威，[tool.ruff] 单一配置；ty 1.5.0 MIT（wheel LICENSE 逐字，Copyright (c) 2025 Astral Software Inc.）整套官方真跑证明，但本批不作第二仓门，mypy 留 tools-verify 类型探针待 QG/Hughes 切门裁定，不对存量加 repo-wide ty 门。单出口 ruff_status/ty_status + 可点入口 ruff-check/ty-check 状态-only 审批门不变，整套官方用法 Actions POC（ruff check JSON/fix/format/rule、ty check 好坏夹具），删自研 0 行诚实，不销账送 QG。
- biome/oxc 留1类分工（2027-01-01 批次15）：@biomejs/biome 2.6.12 MIT OR Apache-2.0（npm tarball LICENSE-MIT 逐字，Copyright (c) 2023 Biome Developers and Contributors）只作前端 lint/format 唯一权威，钉版 devDependency + frontend/biome.json 单一配置 + lint:biome；oxlint 1.100.0 MIT（npm tarball LICENSE 逐字，Copyright (c) 2024-present VoidZero Inc. & Contributors、Copyright (c) 2023 Boshen）整套官方真跑证明，但本批不作第二仓门，不加 oxlint devDependency/仓门待 QG/Hughes 切门裁定。单出口 biome_status/oxc_status + 可点入口 biome-check/oxc-check 状态-only 审批门不变，整套官方用法 Actions POC（biome check 好坏夹具/format stdin、oxlint 好坏夹具 no-debugger），删自研 0 行诚实，不销账送 QG。
- esbuild/rolldown 留1类分工（2027-01-01 批次16）：vite ^5.4.10（全部 frontend build:* 脚本）留前端构建唯一权威；esbuild 0.28.2 MIT（npm tarball LICENSE.md 逐字，Copyright (c) 2020 Evan Wallace）只作 vite 下 minifier 权威，钉版 devDependency + vite 配置 minify: "esbuild"；rolldown 1.6.0 MIT（npm tarball LICENSE 逐字，Copyright (c) 2024-present VoidZero Inc. & Contributors，THIRD-PARTY-LICENSE 已注）整套官方真跑证明，但本批不作第二打包权威，不加 rolldown devDependency/配置待 QG/Hughes 切门裁定。单出口 esbuild_status/rolldown_status + 可点入口 esbuild-check/rolldown-check 状态-only 审批门不变，整套官方用法 Actions POC（两家 bundle+minify 后 node 执行=5、esbuild transform 去类型、坏导入 unresolved），删自研 0 行诚实，不销账送 QG。
- vite/uv 留1类分工（2027-01-01 批次17）：vite 5.4.21 MIT（npm tarball LICENSE.md 逐字，Copyright (c) 2019-present, VoidZero Inc. and Vite contributors，包内 bundled 依赖许可证已注）为前端构建唯一权威，devDependency ^5.4.10/package-lock 钉 5.4.21、全部 frontend build:* 脚本 vite build，rolldown 维持批次16 证明未切换不作第二打包权威；uv 0.14.0 MIT OR Apache-2.0（wheel LICENSE-MIT 逐字，Copyright (c) 2025-2026 Astral Software Inc.、Copyright (c) 2026 OpenAI，另 LICENSE-APACHE；旧 Apache-2.0 单写登记本批订正）为 Python 包/项目锁面唯一权威（uv.lock、CI 哈希钉版装入），pip 只作哈希钉版 CI 安装器不作第二解析器。单出口 vite_status（本批补）/uv_status + 可点入口 vite-check（本批补）/uv-check 状态-only 审批门不变，整套官方用法 Actions POC（vite build 夹具 dist+坏导入、uv init/lock/sync/run/pip-list/compile+坏包），删自研 0 行诚实，不销账送 QG。
- polars/duckdb 留1类分工（2027-01-01 批次18）：polars 2.2.0 MIT（wheel licenses/LICENSE 逐字，Copyright (c) 2025 Ritchie Vink、NVIDIA portions，付费 Nanook 永不拿）只作 dataframe/lazy 查询面，dataframe extra 精确钉版；duckdb 2.0.1 MIT（wheel licenses/LICENSE 逐字，Copyright 2018-2026 Stichting DuckDB Foundation）为用量账本 SQL 只读聚合唯一权威，analytics extra、单出口 analytics_query（全仓唯一 import duckdb）、SQLite 账本唯一真相不落账。单出口 polars_status/analytics_query + 可点入口 polars-check/duckdb-check（本批补）状态-only，整套官方用法 Actions POC（polars lazy/SQL/parquet、duckdb SQL/quantile/parquet、同夹具 totals 交叉一致、坏列报错），删自研 0 行诚实，不销账送 QG。
- langgraph/langfuse 留1类分工（2027-01-01 批次19）：langgraph 1.3.6 MIT（wheel licenses/LICENSE 逐字，Copyright (c) 2024 LangChain, Inc.）整套官方真跑证明（StateGraph 条件边/InMemorySaver 检查点/interrupt 恢复/状态历史），但 B-15 shadow 已删不复活、src 零 langgraph import、Jarvis Agent 循环留运行权威，钉版预置单出口 langgraph_status + 可点入口 langgraph-check 状态-only，切换待 QG/Hughes 裁定 NOT_VERIFIED；langfuse SDK 5.4.0 MIT（wheel licenses/LICENSE 逐字，Copyright (c) 2022 Finto Technologies，服务端/ee 永不拿）为 LLM 可观测 SDK 唯一权威，OTel 留唯一追踪权威，单出口 langfuse_status + 入口 langfuse-check，整套官方用法 Actions POC（span/generation/score 经 OTLP+scores 捕获，与 langgraph 图 total 交叉一致、坏节点报错），删自研 0 行诚实，不销账送 QG。
