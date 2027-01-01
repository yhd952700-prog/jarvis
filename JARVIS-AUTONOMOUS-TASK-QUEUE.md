# JARVIS Autonomous Task Queue

Authoritative pool lives in the persistent store
`.jarvis-autonomous/tasks.db`, managed by `scripts/autonomous_scheduler.py`.
This file is the human-readable snapshot; the store is the truth. Refresh
with `python3 scripts/autonomous_scheduler.py status`.

Seeded 2026-12-31: 20 tasks (12 route queue + 8 replenishment).
Replenished 2026-12-31 (reliability queue empty, done 4): +3 real debts
from 179 face ledger / G audit — face5 remaining eval judgements
disposition (P1 light), face1 cachetools frontend entry (P2 light),
garak Actions true-run NOT_VERIFIED debt (P3 heavy).
Replenished 2027-01-01 (reliability pending empty, litellm awaiting QG):
preview watchdog reschedule-failure fallback (P1 light, probe-proven)
+ preview manager singleton double-create race (P2 light, replenish).

## Route 1 ci — CI修红线
- CI 26 unique FAILED terminal adjudication (heavy/Actions)
- Release shard rc=-15 timeout/JUnit debt (heavy/Actions)
- Replenish: 196 old-interface migration batch; Windows install/upgrade/rollback prep

## Route 2 voice — 语音换面
- Voice face FunASR/sherpa whole official set (heavy/Actions)
- Voice regression: recognition errors + exception paths
- Replenish: TTS CosyVoice/VoxCPM winner evaluation

## Route 3 reliability — I/J可靠性
- I/J next true-run expansion (v75+)
- Agent interrupt recovery + idempotency drill
- Replenish: five-pages per-page fix; true-backend rehearsal gates (no formal switch)

## Route 4 sbom — SBOM配套
- SBOM npm/python rows for OSS faces 4-10
- Contradiction mines: opik/posthog/cua/openclaw disposition
- Replenish: 179/714 OSS ledger next winner install batch

## Route 5 database — H数据库
- H old-data compatibility shapes drill
- sqlite3 direct vs sqlalchemy choose-one (89 files)
- Replenish: Postgres dual-track verification

## Route 6 vector — 向量换面
- Vector face qdrant whole official set verification (heavy/Actions)
- Embedding adaptation + retrieval quality eval (heavy/Actions)
- Replenish: mem0 true-model extraction+recall run

Rules: dependency-satisfied only; one owner per task (atomic claim+lease);
completion never self-closes; QG pass auto-claims next, fail = rework;
empty queue auto-replenishes from approved backlogs; max 1 heavy local.
