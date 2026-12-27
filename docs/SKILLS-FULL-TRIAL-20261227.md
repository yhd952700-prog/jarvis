# 技能602+工具42 全量试跑全表 (Hughes令 2026-12-27)

方法: 技能逐个加载 SKILL.md(frontmatter/中文名/目录同步/正文/引用文件全核)+按流程步骤样本产出草稿骨架; 知识型技能按正文样本答题骨架; 带脚本13件逐个真跑(空输入诚实失败)。工具逐个真执行安全样例(本地夹具/本地HTTP/真联网检索), 隔离数据目录。

## 结论
- 技能 602/602 能用: 565 步骤型 + 37 知识型; 44 件上游断链引用(提取时剥掉的文件)本轮已修为纯文本并加守卫, 复跑零断链。
- 工具 42: 能用 26 / 待装 14 / 待网络验证 1(map_osm_search 本机代理超时, 诚实 unavailable) / 未接线 1(qrcode 目录标 available=false)。
- 未验如实: 真模型自动调用技能待 Hughes 连模型; 待装件装好后须逐个复试; Windows 真机未验。

## 工具42全表
| 工具 | 结论 | 样例证据 |
|---|---|---|
| calculate | 能用 | {"expression": "2+3*4", "result": 14, "type": "int"} |
| base64_text | 能用 | {"success": true, "data": "aGVsbG8=", "bytes_data": null, "original_size": 5, "encoded_size": 8, "error": null, "variant": "standard"} |
| hash_text | 能用 | {"algorithm": "sha256", "input_type": "bytes", "input_size": 5, "hex_digest": "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824", "bit_length":  |
| convert_units | 能用 | {"value": 10.0, "from_unit": "km", "to_unit": "mi", "result": 6.2137, "category": "length", "precision": 4, "formatted": "6.2137 mi"} |
| timezone_time | 能用 | {"timezone": "Asia/Shanghai", "time": "2026-12-27 19:56:24", "date": "2026-12-27", "time_only": "19:56:24", "offset_hours": 8, "offset_str": "UTC+08:00", "abbre |
| generate_uuid | 能用 | cd132cea-7b25-4f9f-bc38-187260cd606a |
| roman_numeral | 能用 | {"input": "2026", "value": 2026, "roman": "MMXXVI", "is_valid": true, "error": null} |
| make_slug | 能用 | {"original": "Hello World Trial", "slug": "hello-world-trial", "length": 17, "words_removed": 0, "options": {"separator": "-", "case": "lower", "language": "en" |
| qrcode | 未接线(目录诚实标不可用) | 未注册,无执行面 |
| knowledge_search | 能用 | {"query": "trial", "total_results": 1, "results": [{"chunk_id": "trial#0", "document_id": "trial", "score": 0.032787, "text": "trial knowledge text", "metadata" |
| knowledge_ingest | 能用 | {"document_id": "trial", "chunks": 1, "knowledge_vectors": 1, "deduplicated": false} |
| web_search | 能用 | {"query": "Jarvis AI agent", "search_phrase": "Jarvis AI agent", "fetched_at": "2026-12-27T11:56:34+00:00", "providers": ["ddgs", "hackernews", "github", "arxiv |
| browser_navigate | 待装 Playwright Chromium | {"success": false, "status": "failed", "error": "浏览器启动失败：chromium: BrowserType.launch: Executable doesn't exist at /home/hatch/.cache/ms-playwright/chromium_hea |
| browser_read | 待装 Playwright Chromium | {"success": false, "status": "failed", "error": "浏览器启动失败：chromium: BrowserType.launch: Executable doesn't exist at /home/hatch/.cache/ms-playwright/chromium_hea |
| browser_click | 待装 Playwright Chromium | {"success": false, "status": "failed", "error": "浏览器启动失败：chromium: BrowserType.launch: Executable doesn't exist at /home/hatch/.cache/ms-playwright/chromium_hea |
| browser_fill | 待装 Playwright Chromium | {"success": false, "status": "failed", "error": "浏览器启动失败：chromium: BrowserType.launch: Executable doesn't exist at /home/hatch/.cache/ms-playwright/chromium_hea |
| browser_submit | 能用 | {"success": false, "status": "approval_not_found", "error": "找不到审批单：nonexistent-trial"} |
| browser_wait | 待装 Playwright Chromium | {"success": false, "status": "failed", "error": "浏览器启动失败：chromium: BrowserType.launch: Executable doesn't exist at /home/hatch/.cache/ms-playwright/chromium_hea |
| browser_tabs | 能用 | {"success": true, "tabs": [], "count": 0, "downloads": []} |
| browser_select | 待装 Playwright Chromium | {"success": false, "status": "failed", "error": "浏览器启动失败：chromium: BrowserType.launch: Executable doesn't exist at /home/hatch/.cache/ms-playwright/chromium_hea |
| browser_evidence | 能用 | {"success": true, "actions": [], "action_count": 0, "downloads": [], "tabs": 0, "held_secrets": 0} |
| voice_transcribe | 能用 | {"success": true, "status": "ok", "text": "", "language": "zh", "engine": "faster-whisper", "model": "small"} |
| voice_speak | 待装语音合成 | {"success": false, "status": "failed", "error": "语音合成还没装好，无法把文字读出来。"} |
| deep_research | 能用 | {"success": true, "status": "ok", "question": "What is Jarvis AI agent?", "report": {"question": "What is Jarvis AI agent?", "sub_questions": ["What is Jarvis A |
| image_generate | 能用 | {"success": true, "status": "ok", "path": "/tmp/jarvis-trial-data/media/images/img-0ffb092d-256x256-20261227-115900.png", "engine": "procedural", "width": 256,  |
| video_generate | 能用 | {"success": true, "status": "ok", "path": "/tmp/jarvis-trial-data/media/videos/videos-20261227-115900.mp4", "engine": "kenburns", "width": 768, "height": 768, " |
| ocr_tesseract | 待装 Tesseract | {"success": false, "status": "unavailable", "error": "本机未装 Tesseract，装好后可用；OCR 首选 RapidOCR 不受影响。"} |
| media_convert_ffmpeg | 能用 | {"success": true, "status": "ok", "engine": "ffmpeg", "format": "mp3", "path": "/tmp/jarvis-trial-data/media/converted/converted-20261227-115909.mp3", "bytes":  |
| media_download_ytdlp | 待装 yt-dlp | {"success": false, "status": "unavailable", "error": "本机未装 yt-dlp，装好后可用。"} |
| map_osm_search | 待网络验证(本机代理超时) | {"success": false, "status": "unavailable", "error": "地图服务连不上，稍后再试。"} |
| tts_piper | 待装 Piper | {"success": false, "status": "unavailable", "error": "本机未装 Piper，装好后可用；首选语音不受影响。"} |
| chart_echarts_spec | 能用 | {"success": true, "status": "ok", "engine": "echarts-spec", "option": {"title": {"text": "trial"}, "xAxis": {"type": "category", "data": ["a", "b"]}, "yAxis": { |
| caldav_calendar_sync | 待装 caldav 库+待账号 | {"success": false, "status": "unavailable", "error": "本机未装 caldav，装好后可用。"} |
| translate_argos | 待装 Argos Translate | {"success": false, "status": "unavailable", "error": "本机未装 Argos Translate，装好后可离线翻译。"} |
| image_pillow_process | 能用 | {"success": true, "status": "ok", "engine": "pillow", "format": "jpg", "path": "/tmp/jarvis-trial-data/images/image-20261227-115925.jpg", "bytes": 708, "width": |
| media_probe_ffprobe | 能用 | {"success": true, "status": "ok", "engine": "ffprobe", "format": "wav", "duration_seconds": 1.0, "streams": [{"codec_type": "audio", "codec_name": "pcm_s16le",  |
| document_docx_text | 待装 python-docx(本环境venv缺,此前系统环境实证代码通) | {"success": false, "status": "unavailable", "error": "本机未装 python-docx，装好后可用。"} |
| data_openpyxl_read | 能用 | {"success": true, "status": "ok", "engine": "openpyxl", "sheet": "Sheet", "sheets": ["Sheet"], "rows": [["a", "b"], [1, 2]]} |
| data_sqlite_readonly | 能用 | {"success": true, "status": "ok", "engine": "sqlite-readonly", "columns": ["x"], "rows": [[42], [42], [42]]} |
| backup_zip_create | 能用 | {"success": true, "status": "ok", "engine": "zipfile", "path": "/tmp/jarvis-trial-data/backups/trial-backup-20261227-115925.zip", "files": 5, "bytes": 10427} |
| network_http_probe | 能用 | {"success": true, "status": "ok", "engine": "http-probe", "status_code": 200, "content_type": "", "elapsed_ms": 1} |
| notify_desktop | 待装 notify-send | {"success": false, "status": "unavailable", "error": "本机未装 notify-send，装好后可发桌面通知。"} |

## 技能602全表
| 技能 | 中文名 | 分类 | 步骤数 | 结论 |
|---|---|---|---|---|
| accessibility | 无障碍设计 | development | 23 | 能用 |
| adding-dbt-unit-test | 给 dbt 模型加单元测试 | data | 27 | 能用 |
| advanced-evaluation | 高级评估校准 | development | 0 | 能用(知识型) |
| agent-activity-log | 员工活动日志表 | operations | 13 | 能用 |
| agent-architecture-audit | 智能体架构审计 | development | 58 | 能用 |
| agent-eval | 智能体评测对比 | development | 22 | 能用 |
| agent-harness-construction | 智能体工具设计 | development | 33 | 能用 |
| agent-introspection-debugging | 智能体自检排错 | development | 63 | 能用 |
| agent-runtime-gateway-smoke-test | 智能体网关冒烟测试 | development | 14 | 能用 |
| agent-security-hardening | 智能体安全加固 | security | 23 | 能用 |
| agent-self-evaluation | 智能体自我评分 | operations | 21 | 能用 |
| agentic-engineering | 智能体工程 | development | 27 | 能用 |
| agora-rtc | Agora 实时音视频 | development | 21 | 能用 |
| ai-first-engineering | AI优先工程 | development | 19 | 能用 |
| ai-regression-testing | AI 回归测试 | development | 13 | 能用 |
| airtable-filters | Airtable 筛选条件 | data | 10 | 能用 |
| airtable-overview | Airtable 数据模型 | data | 0 | 能用(知识型) |
| algolia-audit | Algolia 搜索审计 | operations | 7 | 能用 |
| algolia-data-modeling | Algolia 数据建模 | data | 28 | 能用 |
| algolia-discovery-planning | Algolia搜索规划 | data | 13 | 能用 |
| algolia-index-configuration | Algolia 索引配置 | data | 28 | 能用 |
| algolia-migration | Algolia 升级迁移 | operations | 11 | 能用 |
| algolia-search-implementation | Algolia 搜索落地清单 | development | 39 | 能用 |
| analytical-method-validation | 分析方法验证 | research | 0 | 能用(知识型) |
| android-accessibility | 安卓无障碍审查 | development | 14 | 能用 |
| android-clean-architecture | 安卓整洁架构 | development | 5 | 能用 |
| android-intent-security | 安卓 Intent 安全 | development | 13 | 能用 |
| android-permissions-security | 安卓权限安全 | development | 13 | 能用 |
| android-testing-setup | 安卓测试搭建 | development | 30 | 能用 |
| animation-vocabulary | 动画术语反查 | development | 37 | 能用 |
| anr-audit-and-fix | 安卓无响应排查 | development | 1 | 能用 |
| api-connector-builder | API连接器搭建 | development | 33 | 能用 |
| api-design | 接口设计 | development | 6 | 能用 |
| archify | 架构图绘制 | engineering | 3 | 能用 |
| architecture-decision-records | 架构决策记录 | development | 45 | 能用 |
| article-writing | 文章写作 | development | 35 | 能用 |
| ask-questions-if-underspecified | 需求不清先问清 | engineering | 24 | 能用 |
| aspnet-core | ASP.NET Core开发 | development | 10 | 能用 |
| async-python-patterns | Python 异步编程 | development | 12 | 能用 |
| automation-audit-ops | 自动化盘点审计 | operations | 59 | 能用 |
| aws-billing-and-cost-management | AWS 账单成本管理 | operations | 16 | 能用 |
| aws-observability | AWS 可观测排障 | operations | 2 | 能用 |
| aws-security | AWS 安全选型 | security | 4 | 能用 |
| aws-well-architected-review | AWS 架构评审 | operations | 2 | 能用 |
| backend-patterns | 后端开发模式 | development | 7 | 能用 |
| banner-design | 横幅设计 | creation | 45 | 能用 |
| benchmark | 性能基准测试 | development | 34 | 能用 |
| benchmark-methodology | 竞品对标方法 | development | 35 | 能用 |
| benchmark-optimization-loop | 基准优化循环 | development | 20 | 能用 |
| bengali-nlp | 孟加拉语文本处理 | development | 7 | 能用 |
| better-typography | 排版优化 | design | 4 | 能用 |
| blender-asset-qa | Blender 资产质检 | design | 0 | 能用(知识型) |
| blender-core | Blender 核心 | design | 0 | 能用(知识型) |
| blender-motion-state-inspection | Blender 动作检查 | creation | 68 | 能用 |
| blueprint | 工程蓝图规划 | development | 17 | 能用 |
| board-setup | 搭建 monday 看板 | operations | 16 | 能用 |
| box-compare-documents | Box 文档对比 | documents | 5 | 能用 |
| brainstorming | 头脑风暴 | development | 11 | 能用 |
| brand-discovery | 品牌访谈梳理 | development | 24 | 能用 |
| brand-voice | 品牌文风提炼 | creation | 46 | 能用 |
| break-ui | 界面压力测试 | development | 9 | 能用 |
| brownfield-retrospective | 老项目复盘 | development | 11 | 能用 |
| browser-qa | 浏览器自动验收 | development | 30 | 能用 |
| budget-variance-explainer | 预算差异讲解 | data | 32 | 能用 |
| building-dbt-semantic-layer | dbt 语义层搭建 | data | 37 | 能用 |
| buildkite-build-failures | Buildkite 构建失败诊断 | operations | 0 | 能用(知识型) |
| buildkite-cache | Buildkite 构建缓存 | operations | 11 | 能用 |
| buildkite-pipelines | Buildkite 流水线 | operations | 22 | 能用 |
| bun-runtime | Bun 运行时 | development | 6 | 能用 |
| camera-systems | 游戏相机系统 | creation | 11 | 能用 |
| canary-watch | 发布后盯守 | operations | 32 | 能用 |
| captions-overlay | 视频字幕叠加 | creative | 10 | 能用 |
| carrier-relationship-management | 承运商管理 | development | 11 | 能用 |
| change-impact | 变更影响分析 | development | 26 | 能用 |
| changelog-automation | 更新日志自动化 | development | 19 | 能用 |
| changelog-generator | 变更日志生成 | documents | 29 | 能用 |
| chaos-engineer | 混沌工程 | operations | 28 | 能用 |
| chaos-engineering | 混沌工程 | operations | 44 | 能用 |
| chdb-sql | chDB 本地 SQL | data | 4 | 能用 |
| chroma-local | Chroma 本地向量库 | data | 45 | 能用 |
| churn-analysis | 客户流失分析 | operations | 17 | 能用 |
| citation-management | 引用管理 | research | 11 | 能用 |
| cli-creator | 命令行工具生成 | development | 18 | 能用 |
| click-path-audit | 点击路径审计 | development | 29 | 能用 |
| clickhouse-architecture-advisor | ClickHouse 架构顾问 | data | 37 | 能用 |
| clickhouse-best-practices | ClickHouse 最佳实践 | data | 46 | 能用 |
| clickhouse-io | ClickHouse 数据库 | development | 11 | 能用 |
| cloudflare-security-audit | Cloudflare 安全审计 | security | 2 | 能用 |
| code-review | 代码审查 | development | 25 | 能用 |
| code-simplification | 代码简化 | development | 22 | 能用 |
| code-tour | 代码导览制作 | development | 34 | 能用 |
| codebase-design | 代码模块设计 | development | 16 | 能用 |
| codebase-onboarding | 代码库上手指南 | development | 48 | 能用 |
| coding-standards | 编码规范 | development | 31 | 能用 |
| commit-craft | 提交信息打磨 | development | 6 | 能用 |
| competitive-platform-analysis | 竞品平台分析 | research | 30 | 能用 |
| competitive-report-structure | 竞品报告整理 | research | 18 | 能用 |
| compose-multiplatform-patterns | Compose 多平台写法 | development | 5 | 能用 |
| compose-performance-audit | Compose 性能审查 | development | 41 | 能用 |
| config-health | 配置健康检查 | development | 13 | 能用 |
| confluent-tuning-advisor | Kafka 调优顾问 | operations | 15 | 能用 |
| constraint-driven-development | 约束驱动开发 | development | 15 | 能用 |
| content-calendar-assembler | 内容日历排期 | creation | 26 | 能用 |
| content-engine | 内容生产系统 | development | 61 | 能用 |
| content-hash-cache-pattern | 内容哈希缓存 | development | 16 | 能用 |
| content-modeling-best-practices | 内容建模 | development | 13 | 能用 |
| contentful-env-analysis | Contentful 环境分析 | data | 11 | 能用 |
| contentful-guide | Contentful 使用指南 | operations | 24 | 能用 |
| context-and-decisions | 术语与决策治理 | development | 15 | 能用 |
| context-budget | 上下文额度检查 | development | 17 | 能用 |
| context-compression | 上下文压缩 | development | 0 | 能用(知识型) |
| context-degradation | 上下文退化诊断 | development | 1 | 能用 |
| context-fundamentals | 上下文基础 | development | 0 | 能用(知识型) |
| context-optimization | 上下文优化 | development | 0 | 能用(知识型) |
| continuous-agent-loop | 智能体持续循环 | development | 12 | 能用 |
| continuous-learning-v2 | 持续学习 | development | 14 | 能用 |
| contract-comparator | 合同版本对比 | operations | 3 | 能用 |
| contract-first | 契约优先协作 | development | 45 | 能用 |
| conventional-commit-review | 提交信息审查 | development | 23 | 能用 |
| convex-advisor | Convex 运行诊断 | operations | 8 | 能用 |
| convex-authz | Convex 权限加固 | development | 1 | 能用 |
| convex-backup | Convex备份演练 | operations | 8 | 能用 |
| convex-bundle-size | Convex 包体积瘦身 | development | 8 | 能用 |
| convex-deploy-guard | Convex 部署守卫 | operations | 6 | 能用 |
| convex-explain-app | Convex 应用讲解 | development | 4 | 能用 |
| convex-migrate-rehearse | Convex迁移预演 | operations | 6 | 能用 |
| convex-verify | Convex 功能验证 | development | 8 | 能用 |
| core-web-vitals | 核心网页指标 | development | 4 | 能用 |
| cost-aware-llm-pipeline | 省钱的大模型流水线 | development | 18 | 能用 |
| cost-tracking | 成本统计 | development | 13 | 能用 |
| council | 四方议事决策 | operations | 62 | 能用 |
| council-multi-model | 多模型复核 | development | 30 | 能用 |
| cpp-coding-standards | C++ 编码规范 | development | 22 | 能用 |
| cpp-testing | C++ 测试 | development | 23 | 能用 |
| crosspost | 多平台同步发布 | creation | 52 | 能用 |
| csharp-testing | C# 测试 | development | 4 | 能用 |
| customer-billing-ops | 客户账单运营 | operations | 57 | 能用 |
| customer-research | 客户研究 | creation | 36 | 能用 |
| customs-trade-compliance | 海关贸易合规 | development | 11 | 能用 |
| dagster-expert | Dagster 数据管道 | data | 2 | 能用 |
| dart-flutter-patterns | Dart 与 Flutter 写法 | development | 15 | 能用 |
| dart-run-static-analysis | Dart 静态分析 | development | 5 | 能用 |
| dashboard-builder | 监控看板搭建 | operations | 44 | 能用 |
| data-analysis-discipline | 数据分析规范 | data | 19 | 能用 |
| data-quality-auditor | 数据质量审计 | data | 44 | 能用 |
| data-throughput-accelerator | 数据搬运加速 | development | 32 | 能用 |
| database-migrations | 数据库迁移 | development | 10 | 能用 |
| dd-audit-ai-activity | Datadog AI 活动审计 | security | 3 | 能用 |
| dd-audit-compliance-report | Datadog 合规证据报告 | security | 4 | 能用 |
| dd-audit-cost-spike-investigation | Datadog 费用突增排查 | operations | 6 | 能用 |
| dd-audit-key-compromise | Datadog 密钥泄漏排查 | security | 6 | 能用 |
| dd-audit-security-investigation | Datadog 安全事件调查 | security | 9 | 能用 |
| deep-research | 深度研究 | research | 33 | 能用 |
| define-goal | 目标定义 | productivity | 42 | 能用 |
| delivery-gate | 交付质量门 | development | 8 | 能用 |
| deno | Deno 项目开发 | development | 6 | 能用 |
| deno-frontend | Deno 前端开发 | development | 9 | 能用 |
| dependency-upgrade | 依赖大版本升级 | development | 13 | 能用 |
| deployment-patterns | 部署模式 | development | 30 | 能用 |
| deprecation-and-migration | 弃用与迁移 | development | 11 | 能用 |
| design-critique | 设计点评 | creation | 41 | 能用 |
| design-handoff | 设计交付说明 | creation | 36 | 能用 |
| design-system | 设计系统 | creation | 28 | 能用 |
| design-taste-frontend | 前端设计品味 | design | 1 | 能用 |
| dev-team | 虚拟开发团队 | development | 29 | 能用 |
| developing-kafka-python-client | Kafka Python 客户端开发 | development | 9 | 能用 |
| diagnosing-bugs | 疑难问题诊断 | development | 8 | 能用 |
| dialogue-systems | 对话系统 | creation | 18 | 能用 |
| discourse-css | Discourse CSS 规范 | development | 6 | 能用 |
| discourse-javascript | Discourse JavaScript 规范 | development | 0 | 能用(知识型) |
| dispatching-parallel-agents | 并行派发智能体 | development | 39 | 能用 |
| django-celery | Django 异步任务 | development | 6 | 能用 |
| django-patterns | Django 开发模式 | development | 5 | 能用 |
| django-perf-review | Django性能审查 | development | 4 | 能用 |
| django-security | Django 安全 | development | 5 | 能用 |
| django-tdd | Django 测试驱动 | development | 4 | 能用 |
| django-verification | Django 全面验证 | development | 22 | 能用 |
| docker-build-strategies | Docker镜像构建 | development | 20 | 能用 |
| docker-compose-patterns | Docker Compose 配置 | development | 43 | 能用 |
| docker-destructive-guardrails | Docker 删除护栏 | operations | 3 | 能用 |
| docker-patterns | Docker 使用模式 | development | 32 | 能用 |
| docker-project-foundations | Docker项目起步 | development | 37 | 能用 |
| docs-collaborator | monday 文档协作 | documents | 6 | 能用 |
| docs-governance | 文档治理分流 | development | 24 | 能用 |
| documentation-lookup | 查最新文档 | development | 32 | 能用 |
| docx | Word 文档处理 | documents | 11 | 能用 |
| domain-modeling | 领域模型梳理 | development | 3 | 能用 |
| dotnet-patterns | .NET 写法规范 | development | 4 | 能用 |
| doubt-driven-development | 质疑式开发 | development | 19 | 能用 |
| dpop-adoption | DPoP 接入 | security | 26 | 能用 |
| durable-objects | Durable Objects开发 | development | 22 | 能用 |
| dynamic-workflow-mode | 动态工作流模式 | development | 41 | 能用 |
| e2e-red-triage | 端到端红灯分诊 | engineering | 2 | 能用 |
| e2e-testing | 端到端测试 | development | 1 | 能用 |
| elasticsearch-cluster-health | Elasticsearch 集群健康诊断 | operations | 11 | 能用 |
| elasticsearch-esql | ES|QL 查询编写 | data | 11 | 能用 |
| elasticsearch-index-design | Elasticsearch 索引设计 | engineering | 18 | 能用 |
| elasticsearch-query-optimization | ES查询优化 | engineering | 22 | 能用 |
| elasticsearch-search-relevance | 搜索相关性优化 | engineering | 14 | 能用 |
| email-best-practices | 邮件最佳实践 | operations | 0 | 能用(知识型) |
| email-ops | 邮件运营 | development | 49 | 能用 |
| enterprise-agent-ops | 企业智能体运维 | development | 24 | 能用 |
| error-handling | 错误处理规范 | development | 10 | 能用 |
| esign-field-placement | 电子签名定位 | development | 4 | 能用 |
| eval-harness | 评估驱动开发 | development | 37 | 能用 |
| evidence-reconciliation | 证据对账 | research | 0 | 能用(知识型) |
| experimental-design | 实验设计 | research | 14 | 能用 |
| exploratory-data-analysis | 探索性数据分析 | data | 28 | 能用 |
| expo-animation | Expo 动画开发 | development | 7 | 能用 |
| expo-data-fetching | Expo 数据请求 | development | 9 | 能用 |
| expo-router | Expo路由导航 | development | 11 | 能用 |
| expo-upgrade | Expo 升级 | development | 34 | 能用 |
| fastapi-patterns | FastAPI 写法 | development | 0 | 能用(知识型) |
| feature-flags-architect | 功能开关设计 | development | 57 | 能用 |
| feature-forge | 功能需求打磨 | development | 30 | 能用 |
| ffmpeg-skill | FFmpeg音视频剪辑 | creation | 15 | 能用 |
| filesystem-context | 文件系统上下文 | development | 0 | 能用(知识型) |
| finance-billing-ops | 财务计费核查 | operations | 57 | 能用 |
| finishing-a-development-branch | 开发分支收尾 | development | 7 | 能用 |
| firebase-crashlytics | Firebase 崩溃监控 | operations | 11 | 能用 |
| firebase-firestore | Firestore 数据库 | development | 15 | 能用 |
| firebase-remote-config-basics | Firebase 远程配置 | development | 21 | 能用 |
| firebase-security-rules-auditor | Firebase规则审计 | development | 14 | 能用 |
| firestore-rules-creation | Firestore 安全规则 | development | 23 | 能用 |
| five-whys | 五问根因分析 | operations | 25 | 能用 |
| fix-layout-shift | 修界面跳动 | development | 4 | 能用 |
| flox-environments | Flox 开发环境 | development | 9 | 能用 |
| flutter-add-widget-test | Flutter 组件测试 | development | 12 | 能用 |
| flutter-dart-code-review | Flutter代码审查 | development | 0 | 能用(知识型) |
| flutter-fix-layout-issues | Flutter 布局修复 | development | 1 | 能用 |
| foundation-models-on-device | 设备端大模型 | development | 13 | 能用 |
| frontend-design-direction | 前端设计方向 | creation | 24 | 能用 |
| frontend-patterns | 前端开发模式 | development | 7 | 能用 |
| frontend-slides | 网页幻灯片制作 | creation | 73 | 能用 |
| fsharp-testing | F# 测试 | development | 4 | 能用 |
| game-feel | 游戏手感 | creation | 8 | 能用 |
| game-ui-ux | 游戏界面体验 | creation | 14 | 能用 |
| gan-style-harness | 生成-评估双智能体 | development | 46 | 能用 |
| general-mail-triage | 邮件分拣 | general | 18 | 能用 |
| general-meeting-notes | 会议纪要整理 | general | 18 | 能用 |
| general-reminder-tasks | 提醒任务解析 | general | 23 | 能用 |
| general-search | 通用搜索 | general | 19 | 能用 |
| general-secretary | 日程秘书 | general | 18 | 能用 |
| general-task-sync | 任务清单合并 | general | 20 | 能用 |
| general-translate | 通用翻译 | general | 19 | 能用 |
| generating-python-installer | Python 安装包制作 | development | 22 | 能用 |
| gestures | 手势交互 | development | 1 | 能用 |
| gh-address-comments | 处理PR评论 | development | 7 | 能用 |
| gh-fix-ci | 修复 GitHub 检查 | development | 35 | 能用 |
| gha-security-review | GitHub Actions 安全审查 | security | 32 | 能用 |
| git-workflow | Git 工作流 | development | 32 | 能用 |
| github-ops | GitHub仓库运营 | development | 44 | 能用 |
| gitops-cluster-debug | GitOps 集群排障 | operations | 28 | 能用 |
| gitops-repo-audit | GitOps 仓库审计 | operations | 12 | 能用 |
| godot-patterns | Godot 游戏写法 | development | 24 | 能用 |
| godot-testing | Godot 游戏测试 | development | 9 | 能用 |
| golang-patterns | Go 开发模式 | development | 4 | 能用 |
| golang-testing | Go语言测试 | development | 5 | 能用 |
| good-readme | 写好说明文件 | development | 22 | 能用 |
| google-workspace-ops | Google 办公套件运营 | operations | 32 | 能用 |
| graphql-operations | GraphQL 操作编写 | development | 12 | 能用 |
| graphql-schema | GraphQL 模式设计 | development | 36 | 能用 |
| grilling | 方案追问 | development | 0 | 能用(知识型) |
| growth-log | 成长日志记录 | development | 21 | 能用 |
| handoff | 交接文档 | general | 0 | 能用(知识型) |
| hexagonal-architecture | 六边形架构 | engineering | 23 | 能用 |
| hono | Hono 开发 | development | 1 | 能用 |
| hono-jsx | Hono界面开发 | development | 9 | 能用 |
| huggingface-datasets | Hugging Face 数据集 | data | 31 | 能用 |
| huggingface-gradio | Gradio 界面搭建 | development | 9 | 能用 |
| huggingface-papers | Hugging Face 论文查阅 | research | 9 | 能用 |
| humanizer | 去 AI 味改写 | general | 3 | 能用 |
| i18n-sync | 多语言文案同步 | development | 4 | 能用 |
| idea-refine | 想法打磨 | general | 43 | 能用 |
| impeccable | 前端设计打磨 | design | 6 | 能用 |
| improve-codebase-architecture | 代码架构改进 | development | 16 | 能用 |
| incident-runbook-templates | 事故处置手册模板 | operations | 31 | 能用 |
| incremental-implementation | 小步增量开发 | development | 13 | 能用 |
| intent-driven-development | 意图驱动开发 | development | 19 | 能用 |
| interview-me | 需求访谈 | general | 10 | 能用 |
| inventory-demand-planning | 库存需求计划 | development | 11 | 能用 |
| investor-materials | 投资人材料 | general | 48 | 能用 |
| iterative-retrieval | 渐进式检索 | development | 27 | 能用 |
| java-coding-standards | Java编码规范 | development | 19 | 能用 |
| jetpack-compose-performance | Compose 性能优化 | development | 7 | 能用 |
| jpa-patterns | JPA 数据层写法 | development | 22 | 能用 |
| json-canvas | JSON 画布 | documents | 29 | 能用 |
| jupyter-notebook | Jupyter 笔记本 | data | 24 | 能用 |
| k6 | k6压测脚本 | engineering | 6 | 能用 |
| kafka-schema-registry | Kafka 模式注册表 | data | 53 | 能用 |
| knowledge-ops | 知识库运维 | development | 69 | 能用 |
| kotlin-backend-jpa-entity-mapping | Kotlin JPA 实体映射 | development | 35 | 能用 |
| kotlin-coroutines-flows | Kotlin 协程与流 | development | 5 | 能用 |
| kotlin-exposed-patterns | Kotlin Exposed 模式 | development | 6 | 能用 |
| kotlin-ktor-patterns | Ktor服务开发 | development | 6 | 能用 |
| kotlin-patterns | Kotlin 写法规范 | development | 5 | 能用 |
| kotlin-testing | Kotlin 测试 | development | 17 | 能用 |
| kotlin-tooling-native-build-performance | Kotlin/Native 构建性能 | development | 20 | 能用 |
| kubernetes-patterns | Kubernetes 模式 | engineering | 21 | 能用 |
| langchain-eval-engineering | 智能体评测工程 | development | 23 | 能用 |
| langfuse | Langfuse 可观测 | data | 14 | 能用 |
| laravel-patterns | Laravel 架构写法 | development | 13 | 能用 |
| laravel-security | Laravel 安全 | development | 6 | 能用 |
| laravel-tdd | Laravel 测试 | development | 6 | 能用 |
| laravel-verification | Laravel全面验证 | development | 19 | 能用 |
| latency-critical-systems | 低延迟系统优化 | development | 28 | 能用 |
| launchdarkly-experiment-hypothesis-builder | 实验假设搭建 | research | 9 | 能用 |
| launchdarkly-flag-cleanup | 功能开关清理 | development | 50 | 能用 |
| launchdarkly-metric-choose | 实验指标选择 | data | 18 | 能用 |
| legacy-modernizer | 老系统现代化 | development | 28 | 能用 |
| level-design | 关卡设计 | creation | 11 | 能用 |
| liquid-glass-design | 液态玻璃设计 | development | 9 | 能用 |
| living-docs-governance | 文档防腐治理 | development | 28 | 能用 |
| llms-visibility | 让 AI 读懂网站 | development | 2 | 能用 |
| logistics-exception-management | 物流异常处理 | development | 10 | 能用 |
| loop-design-check | 循环设计检查 | development | 4 | 能用 |
| maintaining-dbt-documentation | 补齐 dbt 文档 | data | 20 | 能用 |
| manim-video | Manim动画讲解 | creation | 39 | 能用 |
| mariadb-query-optimization | MariaDB 查询优化 | data | 7 | 能用 |
| mariadb-system-versioned-tables | MariaDB 时态版本表 | data | 0 | 能用(知识型) |
| mariadb-vector | MariaDB 向量检索 | data | 0 | 能用(知识型) |
| market-research | 市场调研 | development | 43 | 能用 |
| market-sizer | 市场规模估算 | research | 3 | 能用 |
| marketing-campaign | 营销活动策划 | creation | 57 | 能用 |
| master-agreement-generator | 主协议生成 | development | 4 | 能用 |
| mcp-builder | MCP服务搭建 | development | 37 | 能用 |
| mcp-dependency-review | MCP 依赖审查 | development | 10 | 能用 |
| mcp-server-patterns | MCP 服务器写法 | development | 11 | 能用 |
| memory-systems | 记忆系统设计 | development | 1 | 能用 |
| metric-reconciliation | 指标对账 | operations | 18 | 能用 |
| microservices-architect | 微服务架构设计 | development | 33 | 能用 |
| migrate-to-deno | 迁移到 Deno | development | 0 | 能用(知识型) |
| migrate-to-rust | 迁移到 Rust | development | 9 | 能用 |
| ml-adoption-playbook | 机器学习落地手册 | development | 17 | 能用 |
| mle-workflow | 机器学习工程流程 | development | 14 | 能用 |
| mobile-native | 移动端原生感优化 | development | 1 | 能用 |
| module-governance | 模块规则治理 | development | 11 | 能用 |
| module-regression | 模块回归治理 | development | 20 | 能用 |
| mongodb-qe-size-estimation | MongoDB 可查询加密容量估算 | data | 12 | 能用 |
| mongodb-query-optimizer | MongoDB 查询优化 | data | 15 | 能用 |
| mongodb-schema-design | MongoDB结构设计 | data | 12 | 能用 |
| mongodb-search-and-ai | MongoDB 搜索与 AI | data | 45 | 能用 |
| monthly-close-runner | 月度结账清单 | data | 3 | 能用 |
| motion-doctrine | 视频动效法则 | creative | 9 | 能用 |
| motion-foundations | 动效基础规范 | development | 27 | 能用 |
| motion-patterns | 动效模式 | development | 28 | 能用 |
| mybatis-patterns | MyBatis 模式 | development | 17 | 能用 |
| mysql-patterns | MySQL使用规范 | engineering | 13 | 能用 |
| n8n-credentials-and-security-official | n8n 凭证与安全 | security | 7 | 能用 |
| n8n-debugging-official | 排查 n8n 工作流 | operations | 20 | 能用 |
| n8n-error-handling-official | n8n 错误处理 | operations | 2 | 能用 |
| nemotron-customize | Nemotron 模型定制 | development | 12 | 能用 |
| nemotron-policy-generator | Nemotron 安全策略 | development | 13 | 能用 |
| nemotron-retrieval-recipes | Nemotron 检索方案 | development | 12 | 能用 |
| neo4j-modeling-skill | Neo4j 图建模 | data | 25 | 能用 |
| neo4j-query-tuning-skill | Neo4j 查询调优 | data | 12 | 能用 |
| nestjs-patterns | NestJS架构规范 | development | 35 | 能用 |
| nextjs-turbopack | Next.js 与 Turbopack | development | 9 | 能用 |
| north-star-metric | 北极星指标 | product | 23 | 能用 |
| notion-apps | Notion 应用搭建 | development | 0 | 能用(知识型) |
| notion-cli | Notion 命令行 | operations | 9 | 能用 |
| nuxt4-patterns | Nuxt 4 写法 | development | 34 | 能用 |
| observability-and-instrumentation | 可观测性埋点 | development | 11 | 能用 |
| obsidian-bases | Obsidian 数据库视图 | documents | 30 | 能用 |
| obsidian-markdown | Obsidian 笔记格式 | documents | 8 | 能用 |
| opensource-pipeline | 开源发布流水线 | development | 30 | 能用 |
| opentelemetry | 可观测性接入 | operations | 9 | 能用 |
| operator-approval-loop | 操作员审批闭环 | development | 15 | 能用 |
| opportunity-solution-tree | 机会解决方案树 | product | 13 | 能用 |
| optimizing-ef-core-queries | EF Core 查询优化 | development | 7 | 能用 |
| orch-add-feature | 新功能全程编排 | development | 9 | 能用 |
| orch-build-mvp | 统筹做最小产品 | development | 12 | 能用 |
| orch-change-feature | 功能改造编排 | development | 11 | 能用 |
| orch-fix-defect | 缺陷修复编排 | development | 11 | 能用 |
| orch-pipeline | 编排流水线引擎 | development | 19 | 能用 |
| orch-refine-code | 统筹重构代码 | development | 9 | 能用 |
| owner-intent-audit | 主人意图核对 | engineering | 8 | 能用 |
| parallel-execution-optimizer | 并行执行优化 | development | 13 | 能用 |
| pdf | PDF 处理 | documents | 0 | 能用(知识型) |
| performance-optimization | 性能优化 | development | 12 | 能用 |
| perl-patterns | Perl 写法规范 | development | 5 | 能用 |
| perl-security | Perl 安全 | development | 6 | 能用 |
| perl-testing | Perl 测试 | development | 11 | 能用 |
| plain-english-translator | 法律条文说人话 | documents | 3 | 能用 |
| plan-arbiter | 方案仲裁评选 | development | 32 | 能用 |
| plan-canvas | 计划画布批注 | development | 13 | 能用 |
| planetscale-change-gates-and-approval-contract | PlanetScale 变更审批 | operations | 40 | 能用 |
| planetscale-postgres-safety-review | PlanetScale 安全审查 | operations | 37 | 能用 |
| planetscale-readonly-inventory | PlanetScale只读盘点 | operations | 52 | 能用 |
| planning-with-files | 文件式计划 | development | 0 | 能用(知识型) |
| pnpm | pnpm 包管理 | development | 0 | 能用(知识型) |
| ponytail | 极简改法 | development | 12 | 能用 |
| ponytail-audit | 仓库质量审计 | development | 33 | 能用 |
| ponytail-debt | 捷径债务清单 | development | 0 | 能用(知识型) |
| ponytail-review | 变更质量审查 | development | 33 | 能用 |
| portable-text-serialization | 富文本转换 | development | 11 | 能用 |
| postgres-patterns | PostgreSQL使用规范 | development | 8 | 能用 |
| pptx | 演示文稿处理 | documents | 0 | 能用(知识型) |
| pre-mortem | 事前验尸 | product | 31 | 能用 |
| prediction-market-oracle-research | 预测市场研究 | research | 26 | 能用 |
| prediction-market-risk-review | 预测市场风险审查 | research | 21 | 能用 |
| pricing | 定价与套餐设计 | creation | 48 | 能用 |
| prisma-cli | Prisma 命令行 | development | 14 | 能用 |
| prisma-client-api | Prisma 客户端接口 | development | 14 | 能用 |
| prisma-orm-setup | Prisma ORM 安装配置 | development | 2 | 能用 |
| prisma-patterns | Prisma 开发模式 | engineering | 9 | 能用 |
| product-capability | 产品能力落地 | operations | 59 | 能用 |
| product-lens | 产品价值诊断 | development | 36 | 能用 |
| product-marketing | 产品营销文档 | creation | 53 | 能用 |
| production-audit | 上线前审计 | development | 52 | 能用 |
| project-flow-ops | 项目流程运营 | operations | 40 | 能用 |
| project-status-report | 项目状态报告 | operations | 18 | 能用 |
| prompt-caching-strategy | 提示词缓存策略 | development | 1 | 能用 |
| prompt-optimizer | 提示词优化 | development | 27 | 能用 |
| prototype | 原型验证 | development | 4 | 能用 |
| pulumi-best-practices | Pulumi 最佳实践 | operations | 24 | 能用 |
| pulumi-component | 写 Pulumi 组件 | operations | 10 | 能用 |
| pulumi-debug-failed-operation | 排查 Pulumi 失败 | operations | 8 | 能用 |
| pydantic | Pydantic数据校验 | development | 8 | 能用 |
| python-patterns | Python 写法规范 | development | 4 | 能用 |
| python-testing | Python 测试 | development | 10 | 能用 |
| python-type-safety | Python 类型安全 | development | 16 | 能用 |
| pytorch-patterns | PyTorch训练规范 | development | 5 | 能用 |
| qdrant-multitenancy | Qdrant 多租户隔离 | data | 8 | 能用 |
| qdrant-search-quality | Qdrant 检索质量 | data | 0 | 能用(知识型) |
| qt-cmake-project | Qt CMake 项目 | development | 8 | 能用 |
| qt-qml-review | Qt QML 代码审查 | development | 9 | 能用 |
| quality-nonconformance | 质量不合格管理 | development | 12 | 能用 |
| quarkus-patterns | Quarkus 写法 | development | 16 | 能用 |
| quarkus-security | Quarkus 安全 | development | 8 | 能用 |
| quarkus-tdd | Quarkus测试驱动 | development | 22 | 能用 |
| quarkus-verification | Quarkus 验证流程 | development | 21 | 能用 |
| r8-analyzer | R8 规则分析 | development | 13 | 能用 |
| rag-architect | RAG 系统搭建 | development | 21 | 能用 |
| rails-security | Rails安全规范 | development | 6 | 能用 |
| ralphinho-rfc-pipeline | RFC 多智能体流水线 | development | 29 | 能用 |
| react-email | React 邮件模板 | development | 34 | 能用 |
| react-native-best-practices | React Native 性能优化 | development | 32 | 能用 |
| react-native-patterns | React Native 写法 | development | 8 | 能用 |
| react-navigation | React Navigation 导航 | development | 5 | 能用 |
| react-patterns | React 开发模式 | development | 22 | 能用 |
| react-performance | React性能优化 | engineering | 7 | 能用 |
| react-router-framework-mode | React Router 全栈模式 | development | 7 | 能用 |
| react-testing | React 组件测试 | development | 25 | 能用 |
| read-the-damn-docs | 先查官方文档 | development | 30 | 能用 |
| receiving-code-review | 接收代码评审 | development | 39 | 能用 |
| recursive-decision-ledger | 递归决策台账 | development | 22 | 能用 |
| redis-core | Redis 核心建模 | engineering | 9 | 能用 |
| redis-observability | Redis 监控 | operations | 5 | 能用 |
| redis-patterns | Redis 使用模式 | engineering | 6 | 能用 |
| redis-search | Redis 搜索设计 | data | 10 | 能用 |
| redis-security | Redis安全加固 | security | 4 | 能用 |
| regex-vs-llm-structured-text | 结构化文本解析选择 | development | 20 | 能用 |
| remotion-video-creation | Remotion 视频制作 | development | 0 | 能用(知识型) |
| render-debug | Render 部署排障 | operations | 23 | 能用 |
| render-monitor | Render 服务监控 | operations | 15 | 能用 |
| render-scaling | Render 扩缩容 | operations | 27 | 能用 |
| repo-scan | 仓库扫描安装 | development | 16 | 能用 |
| requesting-code-review | 请求代码审查 | development | 20 | 能用 |
| research | 深度调研 | general | 2 | 能用 |
| research-ops | 调研核查流程 | research | 44 | 能用 |
| research-visuals | 调研报告配图 | research | 1 | 能用 |
| retrieval-diagnostics | 检索诊断 | development | 0 | 能用(知识型) |
| retro | 编程复盘 | development | 5 | 能用 |
| returns-reverse-logistics | 退货逆向物流 | development | 11 | 能用 |
| review-a-skill | 技能入库审查 | engineering | 15 | 能用 |
| review-mining | 评论痛点挖掘 | research | 41 | 能用 |
| rules-distill | 技能规则提炼 | development | 21 | 能用 |
| rust-patterns | Rust 写法规范 | development | 4 | 能用 |
| rust-testing | Rust 测试 | development | 12 | 能用 |
| safety-guard | 危险操作防护 | development | 16 | 能用 |
| sales-enablement | 销售资料赋能 | creation | 43 | 能用 |
| santa-method | 双人对抗验证 | development | 10 | 能用 |
| save-systems | 存档系统 | development | 11 | 能用 |
| search-first | 先搜再写 | development | 35 | 能用 |
| secret-serialization | 密钥泄露排查 | security | 8 | 能用 |
| secrets-management | 密钥安全管理 | security | 54 | 能用 |
| secure-github-actions | GitHub Actions 加固 | security | 28 | 能用 |
| secure-npm-package | npm 包安全发布 | security | 8 | 能用 |
| security-bounty-hunter | 安全赏金猎手 | security | 27 | 能用 |
| security-model | 安全模型文档 | security | 7 | 能用 |
| security-review | 安全审查清单 | development | 7 | 能用 |
| security-threat-model | 安全威胁建模 | security | 40 | 能用 |
| selenium-patterns | Selenium 测试规范 | development | 32 | 能用 |
| seo | SEO 优化 | development | 47 | 能用 |
| seo-aeo-best-practices | SEO 与 AEO 优化 | marketing | 10 | 能用 |
| shellcheck-configuration | ShellCheck配置 | development | 16 | 能用 |
| shipping-and-launch | 上线发布准备 | development | 10 | 能用 |
| short-video-distribution | 短视频分发 | creation | 23 | 能用 |
| simplify-codebase | 代码库简化审计 | engineering | 3 | 能用 |
| sinch-mailgun-inspect | Mailgun 邮件检查 | development | 10 | 能用 |
| sinch-mailgun-validate | Mailgun 邮箱验证 | development | 8 | 能用 |
| sinch-number-lookup-api | Sinch 号码查询 | development | 7 | 能用 |
| skill-comply | 技能遵循度测量 | development | 21 | 能用 |
| skill-creator | 技能创建改进 | development | 20 | 能用 |
| skill-scout | 技能搜寻 | development | 25 | 能用 |
| skill-security-audit | 技能安全审计 | security | 22 | 能用 |
| skill-stocktake | 技能盘点 | development | 20 | 能用 |
| skills-visibility | 技能目录发布 | development | 4 | 能用 |
| slo-implementation | 服务目标落地 | operations | 33 | 能用 |
| socratic-tutor | 苏格拉底辅导 | general | 20 | 能用 |
| spec-miner | 规格挖掘 | development | 26 | 能用 |
| springboot-patterns | Spring Boot 模式 | development | 6 | 能用 |
| springboot-security | Spring安全规范 | development | 27 | 能用 |
| springboot-tdd | Spring Boot 测试驱动 | development | 17 | 能用 |
| springboot-verification | Spring Boot 全面验证 | development | 11 | 能用 |
| sql-optimization-patterns | SQL 优化 | data | 37 | 能用 |
| statistical-analysis | 统计分析 | data | 39 | 能用 |
| stay-within-limits | 用量限额守卫 | development | 15 | 能用 |
| stitch-taste-design | Stitch 设计规范 | development | 47 | 能用 |
| strategic-compact | 上下文压缩时机 | development | 15 | 能用 |
| stripe-best-practices | Stripe接入规范 | development | 1 | 能用 |
| stripe-implementation-planner | Stripe 接入规划 | development | 21 | 能用 |
| supabase | Supabase 开发 | development | 3 | 能用 |
| supabase-postgres-best-practices | Postgres 最佳实践 | data | 12 | 能用 |
| supplier-evaluation | 供应商评分分级 | trade | 14 | 能用 |
| swift-actor-persistence | Swift 数据持久化 | development | 18 | 能用 |
| swift-concurrency-6-2 | Swift并发编程 | development | 16 | 能用 |
| swift-protocol-di-testing | Swift 可测性注入 | development | 18 | 能用 |
| swiftui-pro | SwiftUI 审查 | development | 37 | 能用 |
| symfony-security-advisory | Symfony 安全公告 | security | 7 | 能用 |
| symfony-security-triage | Symfony 安全分诊 | security | 23 | 能用 |
| symfony-security-variant-analysis | Symfony 安全变体分析 | security | 19 | 能用 |
| systematic-code-development | 系统化代码开发 | development | 8 | 能用 |
| tailwind-best-practices | Tailwind 写法 | development | 7 | 能用 |
| task-management | 管理 monday 任务 | operations | 27 | 能用 |
| taste | 音乐视频创意指导 | creation | 30 | 能用 |
| taste-copywriting | 界面文案写作 | general | 4 | 能用 |
| taste-data-picture | 数据画面设计 | design | 0 | 能用(知识型) |
| taste-distillation | 风格蒸馏 | creation | 7 | 能用 |
| taste-image-direction | 图片编排方向 | design | 0 | 能用(知识型) |
| tdd | 测试驱动开发 | development | 3 | 能用 |
| teach | 教学辅导 | productivity | 10 | 能用 |
| team-agent-orchestration | 团队智能体统筹 | development | 35 | 能用 |
| tech-debt | 技术债治理 | engineering | 3 | 能用 |
| terminal-opener | 终端打开器 | development | 0 | 能用(知识型) |
| terraform-patterns | Terraform基础设施 | engineering | 30 | 能用 |
| test-collaboration | 测试资产治理 | development | 37 | 能用 |
| test-review | 测试质量审查 | development | 8 | 能用 |
| test-value | 测试价值审计 | engineering | 4 | 能用 |
| the-fool | 唱反调质疑 | general | 34 | 能用 |
| tinystruct-patterns | tinystruct框架开发 | development | 0 | 能用(知识型) |
| token-budget-advisor | 回答深度选择 | development | 19 | 能用 |
| tool-design | 工具设计 | development | 0 | 能用(知识型) |
| trade-social | 外贸社媒获客 | trade | 18 | 能用 |
| trade-sourcing | 外贸选品询价 | trade | 17 | 能用 |
| trade-website | 独立站运营核对 | trade | 19 | 能用 |
| train-sentence-transformers | 句向量模型训练 | data | 8 | 能用 |
| transformers-js | 浏览器端机器学习 | development | 15 | 能用 |
| triage | 问题分诊 | development | 24 | 能用 |
| triage-flaky-test | 不稳定测试排查 | development | 22 | 能用 |
| troubleshoot-otel | Datadog 链路追踪排障 | operations | 6 | 能用 |
| troubleshooting-dbt-job-errors | 排查 dbt 任务失败 | data | 21 | 能用 |
| turso-db | Turso 本地数据库 | data | 11 | 能用 |
| twilio-debugging-observability | Twilio 排错与监控 | operations | 16 | 能用 |
| twilio-messaging-channel-advisor | Twilio渠道选型 | operations | 35 | 能用 |
| twilio-reliability-patterns | Twilio 可靠性写法 | engineering | 8 | 能用 |
| typescript-patterns | TypeScript 写法 | development | 6 | 能用 |
| ui-canvas | 界面画布预览 | development | 12 | 能用 |
| ui-demo | 界面演示录制 | creation | 31 | 能用 |
| unified-notifications-ops | 统一通知运维 | operations | 86 | 能用 |
| upstash-qstash-js | Upstash QStash 消息队列 | development | 16 | 能用 |
| upstash-ratelimit-js | Upstash 接口限流 | development | 7 | 能用 |
| upstash-workflow-js | Upstash 持久工作流 | development | 17 | 能用 |
| using-dbt-state | 用好 dbt 状态复用 | data | 3 | 能用 |
| using-git-worktrees | Git 工作树隔离 | development | 5 | 能用 |
| uv-package-manager | uv 包管理 | development | 28 | 能用 |
| ux-a11y-audit | 无障碍审计 | design | 2 | 能用 |
| ux-copy | 界面文案写作 | creation | 31 | 能用 |
| validate-data | 数据分析质检 | data | 29 | 能用 |
| vendor-risk-assessor | 供应商风险评估 | security | 4 | 能用 |
| vercel-composition-patterns | React 组件组合 | development | 17 | 能用 |
| vercel-react-view-transitions | React 页面过渡动画 | development | 4 | 能用 |
| verification-before-completion | 完成前验证 | development | 25 | 能用 |
| verification-loop | 编码验证闭环 | development | 7 | 能用 |
| viewport-audit | 视口审计 | design | 6 | 能用 |
| visual-explainer | 可视化讲解 | design | 10 | 能用 |
| vite-patterns | Vite 构建写法 | development | 10 | 能用 |
| vitest | Vitest 单元测试 | development | 7 | 能用 |
| vue-patterns | Vue 开发模式 | engineering | 23 | 能用 |
| weaviate-best-practices | Weaviate 最佳实践 | data | 0 | 能用(知识型) |
| weaviate-cookbooks | Weaviate 方案菜谱 | data | 0 | 能用(知识型) |
| web-design-guidelines | 网页界面规范审查 | development | 8 | 能用 |
| web-perf | 网页性能审计 | development | 27 | 能用 |
| web-perimeter-owasp-2025-audit | 网站外围安全审计 | security | 20 | 能用 |
| webapp-testing | 网页应用测试 | development | 16 | 能用 |
| websocket-engineer | WebSocket 实时通信 | development | 16 | 能用 |
| windows-desktop-e2e | Windows桌面端到端测试 | development | 9 | 能用 |
| wix-design-system | Wix 设计系统 | design | 6 | 能用 |
| wix-docs | Wix 文档查询 | development | 3 | 能用 |
| wix-headless | Wix 无头站点 | development | 11 | 能用 |
| workers-best-practices | Workers 最佳实践 | development | 2 | 能用 |
| workers-profiling | Workers 性能剖析 | operations | 9 | 能用 |
| workspace-surface-audit | 工作区全面审计 | development | 60 | 能用 |
| writing-for-agents | 给智能体写文档 | development | 6 | 能用 |
| writing-plans | 实施计划编写 | development | 17 | 能用 |
| writing-user-docs | 写用户文档 | documents | 16 | 能用 |
| xlsx | 电子表格处理 | documents | 2 | 能用 |
| yoruba-localization-testing | 约鲁巴语本地化测试 | development | 28 | 能用 |
| zoom-oauth | Zoom OAuth 授权 | security | 10 | 能用 |
| zoom-rest-api | Zoom REST 接口 | operations | 25 | 能用 |
| zoom-webhooks | Zoom Webhook 事件 | development | 15 | 能用 |
