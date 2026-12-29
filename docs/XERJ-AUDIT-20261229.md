# XERJ audit (2026-12-29)

Queue 92. xerj-org/xerj, ~2.8万 stars (queue snapshot; search
sources 28,062 stars 2026-12-29, release v1.0.0-rc.107),
Rust single-binary local search engine + agent memory,
MCP + Elasticsearch-compatible API, autoindex code/docs/
logs/PDF, BM25+vector+hybrid RRF, /_memory/{namespace}.

Licence: public engine Apache-2.0 (multi-source verified;
LICENSE original text not fetched this batch -- browser
fetch failed, marked unverified). Release binaries bundle
proprietary Query-1 (rc.101+) / Query-1.5 (rc.106+) model
crates built from a private tree and differ from the public
source -- design learned from the public engine only,
release binary and Query-1/1.5 not taken, nothing installed
or run, no real account touched. Trade is one job Jarvis
does, not singled out as core.

## Three piles

- Already stronger: approval gate / outbound always asks,
  Space isolation (memory never crosses Space/user), no
  default model, spend caps, telemetry default off,
  localhost binding, memory provenance, hybrid alpha/RRF
  judgements (Weaviate/Vespa/Meilisearch batches), collection
  model/dimension binding (Chroma batch), offline-session
  claim (Jan batch).
- Missing and worth learning (landed): local-index claim
  judgement. XERJ autoindexes a whole folder zero-config
  and its release binary is not its public source; Jarvis
  had no sole authority naming when an index may wear the
  "indexed locally" claim. Landed
  `index_value.judged_local_index_claim/local_index_may_claim`:
  owner-specified scope, data dir separate from indexed
  source (no indexing itself), namespace bound to
  Space+user, local embedder only (neural download needs
  owner consent, remote embedder is egress), auth-disabled
  never wears the clean claim and exposed beyond loopback
  refuses, release binary not public source refuses,
  garbage reads None and never claims indexed.
- Not learning: whole Rust engine as second retrieval/
  memory authority, proprietary Query-1/1.5, curl|sh
  install, agent-sent field reports without asking
  (outbound always asks), full Elasticsearch API surface,
  RC format churn as stable storage.
- Registered triggers: RC data-format migration/rollback
  judgement, symbol file:line citation provenance
  judgement, autoindex file-type admission judgement --
  pending real local-index wiring.

## Mockery (60 methods, every completion, incl. work style)

Method 2: theirs single binary really indexes and
remembers over MCP today; Jarvis landed one index-claim
judgement, real local search/memory not connected to the
owner's day. Method 1: ~2.8万 stars, three-platform single
file, against CI red / real backend not connected / Windows
unverified / no formal package / Release zero -- old four
all owed. Work style: first line stopped and handed over
only a journal, this takeover's worktree was recycled
mid-flight and rebuilt, judgement journals pile up while
real wiring stays unconnected, ci-watch report owed three
days. Method 23: theirs downloads one file and runs,
Jarvis download point is air. Method 29: local search
level with flights/companion chat/trade, none truly
connected. Seven hats: owner-double cannot use this
judgement alone; evidence judge accepts guard green only,
not connection; paying customer pays nothing yet; wild dog
sees paper. Commitment: real local index wiring after
backend cutover, date not promised here. Blind draw:
seed-92 random case returned
refuse_data_dir_inside_source as judged.

## Verification

Guard red first (collection ImportError) then green
5 passed; narrow regression xerj+jan+index-check
15 passed (`--noconftest` labelled, terminal state by CI);
ruff F,E9 clean. Unverified: LICENSE original text,
their runtime, CI terminal, full conftest, real
local-index/memory wiring, Windows real machine,
Hughes visual check.
