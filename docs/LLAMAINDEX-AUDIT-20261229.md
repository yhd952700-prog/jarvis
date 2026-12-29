# LlamaIndex audit 20261229 (not in QUEUE 146, assigned directly)
Object: run-llama/llama_index, 53,425 stars, 498 releases,
HEAD 84453fa (2026-12-29 crawl). Licence text verified: MIT,
Copyright (c) Jerry Liu. Direct code use permitted with notice;
this batch learned design only, no code copied. Static audit of
public LICENSE/README only; temp clone read-only, not installed,
not run, no account, no LlamaParse cloud. Trade is just one job
Jarvis does, not core, not a separate mockery category.

## Three piles
- Already stronger: approval gate / hard floor always on, Space
  isolation, no default model preselected (their examples default
  OpenAI key + model), spend caps, memory provenance, telemetry
  off, refusal never reads success. Their cloud LlamaParse is the
  company focus now; Jarvis stays local-first.
- Missing worth learning (landed): document ingest dedup
  judgement in src/common/ingest_value.py sole authority
  judged_document_ingest/document_ingest_may_run: no stored hash
  -> ingest_new, identical sha256 -> skip_unchanged (no wasteful
  re-embedding, no duplicate nodes), different -> reingest_changed
  (replace old nodes, never append beside them), garbage stored
  hash -> None (unknown state never guessed as unchanged, which
  would silently drop new content).
- Not learning: whole framework as second RAG authority (300+
  integration packages), LlamaParse cloud/account default,
  in-memory default store as persistence, Settings global default
  model/embedder, agent/workflow stack as second execution
  authority.
- Trigger register: node provenance citation judgement (answer
  cites only retrieved nodes with doc id + score + Space match),
  chunk overlap bounds, rerank top-k bounds, index persistence
  version judgement. Await real RAG wiring.

## Mockery (60 methods, evidence, every completion mocked)
[法2] They ingest and query private docs in five lines; Jarvis
real document Q&A not wired to owner daily use - dedup judgement
repaid, real RAG owed. [法1] 53k stars, 498 releases, pip
installs and runs vs CI red / real backend not connected /
Windows unverified / no formal package / Release zero - all
owed, anti-fans top-dead staring. [法30] Their README admits
focus shifted to paid cloud; Jarvis has no package to shift from.
[法29] Any-job spot check: document Q&A is one job among many,
same level as booking, scheduling, chatting - not core.
