# HKUDS nanobot / LightRAG open-source audit 2026-12-26

Baseline integration/jarvis-2.0 473e2e03e. Hughes asked whether HKUDS
(Hong Kong University Data Intelligence Lab) code can be given to Jarvis;
parent brief: audit small pieces (multi-channel, memory, retrieval),
do not replace the whole core, report a list. Hughes execution-risk
default consent applies to Jarvis own verified code only.

Method: shallow clones read as plain text only
(~/workspace/jarvis-upstream/hkuds/{nanobot,LightRAG}); no upstream
code was run, installed, imported, or copied into Jarvis in this slice.
Upstream heads at clone time: nanobot 490831489f58 (2026-12-26),
LightRAG df498b73c5f8 (2026-12-25). Star counts quoted to Hughes
(~44k / ~39.7k) are search-result figures, not re-measured here.

## Licences (verified in-tree LICENSE + pyproject)
- nanobot: MIT, Copyright (c) 2025-present Xubin Ren and the nanobot
  contributors; package nanobot-ai 0.5.1, Development Status Alpha,
  Python >=3.11. THIRD_PARTY_NOTICES.md present; tui/ carries its own
  licences + RELINKING/SOURCE_OFFER (do not take tui/ without a
  separate licence read). desktop/ has its own LICENSE.
- LightRAG: MIT, Copyright (c) 2025 LightRAG Team; package
  lightrag-hku (lightrag-cli pinned 1.5.9), Development Status Beta,
  Python >=3.11.
- Both MIT = licence-compatible with Jarvis MIT, provided copyright
  and permission notices are kept for any copied portion (NOTICE/SBOM
  same round). No AGPL/SSPL/BSL surface found in the two root
  licences; transitive deps still need per-dep audit before any
  direct-dependency adoption.

## nanobot verdict: borrow-design / extract-small, never whole core
Jarvis already owns the agent core, Bot/Space isolation, approval
gates, task ledger, workbench. nanobot is a second personal-agent
runtime (agent/, gateway/, webui/, desktop/, providers/, cron/,
triggers/, update_* family): adopting it whole would create a second
authority and break Space isolation / approval semantics. Reject
whole-runtime, WebUI, desktop, updater.
- Multi-channel (channels/, docs/chat-apps.md): Telegram, Discord,
  Slack, WhatsApp, WeChat/Weixin, Feishu, DingTalk, QQ/Napcat, WeCom,
  Matrix, Teams, Signal, Email, Linear; pairing codes, allowFrom,
  groupPolicy mention/open/allowlist. Jarvis surface: gateway/channels,
  ai/channels, messaging sweeps, OpenClaw channel envelope. Borrow:
  pairing-code UX, per-channel groupPolicy vocabulary, listen-mode
  bounded buffer (Matrix), ambiguous-send no-retry (WhatsApp Agent).
  Extract candidate ONLY when Hughes opens a named channel (e.g.
  Telegram/Feishu/WeChat true send): port that one channel adapter
  behind Jarvis channel envelope + approval gate, delete any Jarvis
  stub it replaces. Trigger not met in this slice (true send waits
  Hughes mailbox/account decisions; WeChat bridge deleted by Hughes).
- Memory (docs/memory.md): four layers active / history.jsonl
  summaries / resident SOUL+USER+MEMORY / wiki on demand; Dream
  consolidation versioned in Git with /dream-restore. Jarvis surface:
  account_memory, kernels/memory, ai/memory, memory_sleep. Borrow:
  Git-versioned memory consolidation with restore point, compact ->
  consolidate two-step naming. Reject: single-agent memory not
  Space-isolated by design (docs say new topic/project does NOT
  isolate; separate instances instead) - conflicts with Jarvis
  Space isolation, must not copy that model.
- Providers/MCP/ACP/skills: Jarvis Model Hub + MCP + ACP core already
  own these; nanobot provider cookbook is reference only.
- Cost: core deps ~44 (anthropic, openai, mcp, agent-client-protocol,
  sigstore pinned, dulwich, readability-lxml, document stack...).
  Direct dependency would bloat installer and duplicate authorities.
  Verdict: no dependency, no code copied this slice.

## LightRAG verdict: trigger-gated retrieval POC, not now
Jarvis retrieval authority today: knowledge/vector_store (SQLite +
FTS5 RRF), common/fulltext_search (tantivy MIT + FTS5 fallback),
knowledge/local_embedding (ONNX bge-small), chunker/extractors/
ingest_jobs, graph_summary_memory. Scale trigger on record:
sqlite-vec/LanceDB/Qdrant only past ~50k chunks; not evidenced met.
- What LightRAG adds: graph+vector dual retrieval (local/global/hybrid/
  mix/naive modes), entity/relation extraction per chunk, role-specific
  LLMs (extract/keyword/query/vlm), rerank binding, native parser
  (tables/equations/images, docx smart_heading), storage matrix
  (Json/NanoVectorDB/NetworkX default = small-scale only per its own
  docs; production = PostgreSQL+pgvector), workspace isolation,
  extraction cache, MCP server + API server + WebUI.
- Why not integrate now: (1) second retrieval authority + second
  storage truth vs Jarvis knowledge store; (2) per-chunk LLM extraction
  cost/latency on every ingest, needs Hughes-connected model + spend
  caps first; (3) core deps nano-vectordb/networkx/pandas/numpy/
  google-genai/pipmaster + api extra (spacy pinned models, langchain-
  text-splitters, MinerU cloud/GPU for PDF) - installer/SBOM weight;
  (4) default storages rewrite whole files, production path needs
  PostgreSQL service Jarvis does not ship; (5) its auth model
  (AUTH_ACCOUNTS/API key, public by default) conflicts with Jarvis
  no-login-wall + localhost/approval gates if server form is taken.
- Borrow now (design only, zero code): role-specific model routing
  vocabulary for extraction vs answer, rerank-by-default gate,
  embedding-space identity record (refuse start on model/dimension
  mismatch), parser-frozen-at-upload record, extraction-cache reuse
  on re-ingest. Check Jarvis knowledge ingest for equivalents before
  building any of these; do not duplicate.
- Trigger for isolated POC (all required): knowledge corpus past
  ~50k chunks OR measured retrieval-quality failure on Jarvis own
  eval set; resident Jarvis on pinned green tree with Hughes-connected
  DeepSeek + spend caps; POC isolated (own venv/data dir, no Jarvis
  data), graph modes vs current RRF on same corpus, cost per ingest
  measured; adoption only as replace-or-reject with old retrieval
  deleted if replaced, NOTICE/SBOM same round.

## This slice
- Zero new dependencies, zero upstream code copied, no UI, no
  fixed-name, no staging/releases, enterprise untouched.
- Guard test tests/test_hkuds_audit_guard.py pins: this register
  present with both verdicts + triggers; pyproject/requirements carry
  no nanobot/lightrag/nano-vectordb dependency (adoption must be a
  deliberate later batch updating this register first).
- Not verified: upstream runtime behaviour, channel live send,
  LightRAG retrieval quality/cost on Jarvis corpus, transitive dep
  licences, Windows. All require the trigger POCs above.
