# 审计逐家倒数 2026-12-30（线8 wiring20）

Hughes 问：一百多家代码怎么不直接给贾维斯？
答：审计当时只写判定没真装真接，干活方式错了。判定不算给，
合本地未推公开未验 CI 不算销账。下面逐家四类倒数，总数对上。

总数 155 家（JOURNAL-*-audit-20261229.md 实数）
= 已直接给 3 + 受限学设计 19 + 待给/待核 133 + 无适合单独销账 0
（无适合须逐家审计证据，未核清前全进待给/待核，不冒充销账）

## 已直接给 3（真依赖在 pyproject，真跑）
playwright-mcp, qdrant, duckdb（playwright/qdrant-client/duckdb）

## 受限学设计 19（AGPL/GPL/BUSL/SSPL/Elastic/PolyForm/MPL/无LICENSE，只学设计找替代，不拿代码）
firecrawl, mineru, typesense, elasticsearch, meilisearch, cherry-studio, context-mode, gitnexus, phoenix, rtk, skyvern, lightpanda, openviking, dsh-go, world-monitor, syncthing, companyos, cua, karpathy-skills

## 待给/待核 133（能直接用还没给，或许可证/触发条件待核；线6巡逻+线8逐家补，估计逐批还）
a2ui, ag-ui, agent-browser, agent-reach, agent-s, agentscope, agno, airflow, anarlog, assistant-ui, astryx, authentik, babylon, browser-use, caddy, caveman, chainlit, chartjs, chroma, chrome-devtools-mcp, claude-mem, codebase-memory, codegraph, cognee, conductor, context7, copilotkit, crawl4ai, crewai, d3, deepagents, deepeval, deepseek-harness, docling, e2b, easyocr, ecc, echarts, ego-lite, electron, excalidraw, faiss, flutter, freefall, funasr, github-mcp, gitleaks, godot, graphify, graphiti, gstack, haystack, hindsight, home-assistant, huginn, hyperframes, infisical, jan, kestra, keycloak, lancedb, langbot, langfuse, langgraph, last30days, leaflet, litellm, livekit-agents, llamaindex, lucene, markitdown, mastra, mattpocock-skills, mem0, mempalace, mermaid, milvus, miniskydive, netbird, node-red, obscura, obsidian-skills, ollama, omniroute, open-code-review, openai-agents, opencli, openhands, opensearch, opik, orca, paddleocr, pansalegrand, pgvector, pipecat, playcanvas, ponytail, posthog, prometheus, promptfoo, r3f, rclone, react-native, restic, rocketchat, ruflo, scrapling, sherpa-onnx, solr, stagehand, stitch-skills, superset, surya, t3code, tauri, temporal, tesseract, thinkflowlab, threejs, trivy, umami, umi-ocr, understand-anything, unstructured, uptime-kuma, vercel-ai-sdk, vespa, wails, weaviate, whisper-cpp, xerj, xiaozhi-esp32, zulip

## 巡逻库另账（非155审计家）
巡逻真装库约50+家，文字工具入口本批后43件、真活98件；
入口未接/未推公开/CI未绿仍欠账，不算销账。
