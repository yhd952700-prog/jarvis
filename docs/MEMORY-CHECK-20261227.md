# Memory residual check — 2026-12-27

Episodic/meta (20261226 b), curated/sleep/watchdog (c), working-memory
dual and account-memory sweep not redone. Residual surface:
`src/knowledge/memory.py` MemoryItem / InMemoryBackend / Mem0Backend /
MemoryManager write faces. Judgement stays in the sole authority
`src/common/memory_value.py` (extended: judged_metadata,
judged_access_count, judged_embedding; flag delegated to
upgrade_value via judged_flag).

Probe-proven defects fixed: container content/metadata (secret
included) stored and persisted, bare-string tags, NaN/inf importance,
container id / non-item crashes, cross-user update hijacking another
user's item, garbage access_count crashing get, string tier / garbage
dates crashing format/export, `use_mem0="false"` enabling mem0,
garbage backend accepted, one bad persisted row killing the whole
load (bad-first lost every good row), secret metadata riding export.

Guards `tests/test_memory_check_20261227.py` red 6 -> green 6.
Regression: knowledge-memory + memory guards b/c run `--noconftest`
under high load; 4 knowledge-memory failures are pre-existing
persist-dir state pollution without conftest isolation (stash
before/after same reds; each passes isolated with a fresh
MEMORY_PERSIST_DIR). Sparse worktree lacks root `error_types.py`;
local runs used a /tmp stub on PYTHONPATH, terminal proof is CI.

Unverified: CI terminal, full conftest, resident old tree, live
mem0/model memory loop, Windows real machine. Not pushed public,
no tags. Stock bad rows are skipped/read-cleaned, not rewritten or
deleted (Hughes approved deletion; backup + list + CI-green round
still required, not done in this line).
