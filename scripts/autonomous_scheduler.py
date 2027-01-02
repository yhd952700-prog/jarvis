#!/usr/bin/env python3
"""JARVIS autonomous task scheduler (Hughes order 2026-12-31 22:23 PST).

Persistent task pool for the six routes. Stdlib only, lightweight on the
1.5-core host; heavy work belongs on GitHub Actions runners.

Guarantees:
- Atomic claim with lease: one task, one owner (BEGIN IMMEDIATE + guarded
  UPDATE, rowcount checked). Duplicate claim is impossible, not unlikely.
- Lease expiry recovery: a dead agent's task returns to the pool.
- Quality Guardian gate: completion goes to awaiting_review; only an
  independent review pass closes it and auto-claims the route's next task.
  Review failure sends it back as rework, never closed.
- Resource throttle: at most one heavy (CPU-intensive) task running
  locally at a time; heavy tasks are flagged for GitHub Actions.
- Replenishment: when a route queue empties, seed pool tasks from real
  approved backlogs (179 OSS ledger, 196 API ledger, five pages, Windows
  release, true-backend integration) are promoted. No busywork invented.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import owner_approval  # noqa: E402

ROUTES = ("ci", "voice", "reliability", "sbom", "database", "vector")
STATUSES = ("pending", "running", "awaiting_test", "awaiting_review",
            "blocked", "done")
HEAVY_LOCAL_LIMIT = 1
DEFAULT_LEASE_SECONDS = 3600
# Hughes 2027-01-01 continuous-dispatch order: 1.5-core host runs at
# most 3 real routes; priority CI > SBOM > database > rest. Other
# routes stay ready_to_claim / resource_waiting, never fake-running.
MAX_CONCURRENT_ROUTES = 3
ROUTE_PRIORITY = {"ci": 0, "sbom": 1, "database": 2,
                  "reliability": 3, "voice": 4, "vector": 5}
BUFFER_TARGET = 2  # pending-ready tasks kept prepared per route
ROUTE_STATES = ("executing", "ready_to_claim", "resource_waiting",
                "blocked", "awaiting_review")

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  route TEXT NOT NULL,
  priority INTEGER NOT NULL DEFAULT 5,
  depends_on TEXT NOT NULL DEFAULT '[]',
  goal TEXT NOT NULL DEFAULT '',
  acceptance TEXT NOT NULL DEFAULT '',
  resource TEXT NOT NULL DEFAULT 'light',
  owner TEXT,
  branch TEXT NOT NULL DEFAULT 'recovery/ci-root-cause-20261231',
  workdir TEXT NOT NULL DEFAULT '~/workspace/recovery/jarvis-baseline-20261231',
  status TEXT NOT NULL DEFAULT 'pending',
  lease_expires REAL,
  attempts INTEGER NOT NULL DEFAULT 0,
  commit_sha TEXT,
  evidence TEXT,
  review TEXT,
  next_task TEXT,
  pool TEXT NOT NULL DEFAULT 'route',
  created_at REAL NOT NULL,
  updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  ts REAL NOT NULL,
  task_id TEXT,
  kind TEXT NOT NULL,
  detail TEXT NOT NULL DEFAULT ''
);
"""

# Real approved backlogs only. pool='route' = active queue per route;
# pool='replenish' = promoted automatically when a route queue empties.
SEED = [
    # route, title, priority, resource, goal, acceptance, pool
    ("ci", "CI 26 unique FAILED terminal adjudication", 1, "heavy",
     "Current batch terminal; red clusters root-cause fixed green",
     "32 shards run, unique FAILED 0 or each root-caused with regression", "route"),
    ("ci", "Release shard rc=-15 timeout/JUnit debt", 2, "heavy",
     "Timeout arithmetic fixed, JUnit archived",
     "Release run green with JUnit evidence", "route"),
    ("voice", "Voice face FunASR/sherpa whole official set", 1, "heavy",
     "Whole upstream set + official usage, delete self-built face",
     "Five conditions + QG pass; workbench voice entry clickable", "route"),
    ("voice", "Voice regression: recognition errors + exception paths", 2, "light",
     "Error/empty/no-mic paths honest, no fake transcript",
     "Regression tests pass, NOT_VERIFIED items labelled", "route"),
    ("reliability", "I/J next true-run expansion (v75+)", 1, "light",
     "Probe-proven defect, fix, anti-recurrence test",
     "Probe before/after + test counts + ruff baseline unchanged", "route"),
    ("reliability", "Agent interrupt recovery + idempotency drill", 2, "light",
     "Kill mid-task, resume without duplicate side effects",
     "Drill evidence, duplicate side effects 0", "route"),
    ("sbom", "SBOM npm/python rows for OSS faces 4-10", 1, "light",
     "Official SBOM tooling, rows match lockfiles",
     "SBOM regenerated, guard tests pass, QG pass", "route"),
    ("sbom", "Contradiction mines: opik/posthog/cua/openclaw disposition", 2, "light",
     "Delete or reclassify each with licence evidence",
     "Ledger consistent, no loser/restricted code installed silently", "route"),
    ("database", "H old-data compatibility shapes drill", 1, "light",
     "Old DB shapes upgrade without row loss",
     "Drill counts + hash equality evidence", "route"),
    ("database", "sqlite3 direct vs sqlalchemy choose-one (89 files)", 2, "light",
     "Single connection authority, no dual-write",
     "Census ratchet down, guards pass", "route"),
    ("vector", "Vector face qdrant whole official set verification", 1, "heavy",
     "Official client usage, index build/update, retrieval eval",
     "Five conditions + QG pass; workbench entry clickable", "route"),
    ("vector", "Embedding model adaptation + retrieval quality eval", 2, "heavy",
     "Measured retrieval quality on fixed set, no model download bloat local",
     "Eval numbers on Actions runner, thresholds honest", "route"),
    # Replenishment pool: real approved backlogs.
    ("ci", "196 old-interface migration batch (migrate before delete)", 3, "light",
     "Next residual references migrated to canonical", "Ledger updated, pins true-run pass", "replenish"),
    ("sbom", "179/714 OSS ledger next winner install batch", 3, "heavy",
     "Winners first, whole official set +配套 same batch",
     "Five conditions + QG pass per project", "replenish"),
    ("reliability", "Five-pages workbench per-page fix (not定版 overwrite)", 3, "light",
     "连接应用/技能/工具/聊天渠道/记忆知识 truly usable in preview",
     "Per-page evidence, liked定版 untouched", "replenish"),
    ("database", "Postgres dual-track verification", 3, "heavy",
     "Dual-track proven or removed, no second authority",
     "Actions-run evidence or deletion commit", "replenish"),
    ("ci", "Windows install/upgrade/rollback prep (full-marks gate)", 3, "heavy",
     "Installer evidence ready for Hughes real-machine acceptance",
     "Checklist + CI artefacts, no early Release", "replenish"),
    ("voice", "TTS CosyVoice/VoxCPM winner evaluation", 3, "heavy",
     "Licence + whole official set evaluation, Actions true-run",
     "Selection evidence, loser not installed", "replenish"),
    ("vector", "Memory face mem0 true-model extraction+recall run", 3, "heavy",
     "Close face-2 debts: recall into prompt, frontend status entry",
     "True run evidence or NOT_VERIFIED with blocker named", "replenish"),
    ("reliability", "True-backend rehearsal gates (no formal switch)", 3, "light",
     "Rehearsal only; formal gateway switch needs Hughes acceptance",
     "Gate evidence list, switch NOT performed", "replenish"),
    # Replenished 2026-12-31 reliability queue empty: real debts from
    # 179 face ledger (face5 QG residue, face1 entry) + G audit garak.
    ("reliability", "Face5 remaining eval judgements disposition", 1, "light",
     "Delete zero-production-caller eval judgement pile in eval_value; "
     "promptfoo whole official set stays sole assertion authority",
     "Symbols gone, guard tests assert absence, promptfoo suite shape kept",
     "replenish"),
    ("reliability", "Face1 cachetools frontend entry Hughes can click", 2, "light",
     "Close face-1 entry debt: clickable status/run surface, no fake green",
     "Entry true-run evidence or honest unavailable, guard tests pass",
     "replenish"),
    ("reliability", "garak red-team eval Actions true-run", 3, "heavy",
     "Close G-audit NOT_VERIFIED: garak truly runs on Actions runner",
     "Actions run evidence with counts, no local model bloat",
     "replenish"),
    # Replenished 2026-12-31 database queue empty after PG dual-track
    # QG pass: H route remaining scope (concurrent write + consistency).
    ("database", "Concurrent write + data consistency regression drill", 1, "light",
     "Multi-process writers lose no rows; FK/Space isolation holds under load",
     "Drill counts + hash/row equality evidence, guards pass",
     "replenish"),
    ("database", "Alembic chain integrity + downgrade round-trip regression", 1, "light",
     "Migration chain single head, upgrade/downgrade round-trip loses no rows",
     "Chain proof + round-trip counts/hash evidence, guards pass",
     "replenish"),
    ("database", "Schema drift gate ORM vs alembic head consistency", 1, "light",
     "ORM metadata and migration head schema agree, no silent drift",
     "Drift census zero or registered exceptions, guard tests pass",
     "replenish"),
    ("database", "Declare 98 migration-only indexes into ORM metadata", 1, "light",
     "Close drift-gate registered exception: indexes declared in ORM, registry shrinks",
     "Registry count down with evidence, drift gate + guards pass",
     "replenish"),
    ("database", "27 migration-only runtime tables authority disposition", 1, "light",
     "Each runtime table declared in ORM or registered single authority with owner",
     "Registry shrinks or per-table authority evidence, drift gate passes",
     "replenish"),
    # Replenished 2027-01-01 database queue empty after
    # database-a3d848e81f62 QG pass: remaining H scope.
    ("database", "Remaining bare-connect census disposition + FK ondelete audit", 1, "light",
     "Bare sqlite3 connects only registered entry bodies; FK ondelete consistent",
     "Census count with per-file authority, guards pass, no dual-write",
     "replenish"),
    ("database", "Encrypted backup/restore + bad-version recovery regression drill", 1, "light",
     "Backup round-trip and bad-version recovery lose no rows",
     "Drill counts + hash equality evidence, guards pass",
     "replenish"),
    # Replenished 2027-01-01 database queue empty after
    # database-164e1338ac8c QG pass: debts named in prior H commits.
    ("database", "Operator-writer backfill script migrate to connection entry", 1, "light",
     "Last operator-writer bare-connect (census candidate) uses sole entry",
     "Census operator-writer zero, guards pass, no dual-write",
     "replenish"),
    ("database", "CLI backup full-manager path Actions verification", 2, "heavy",
     "Close NOT_VERIFIED: Go hash engine CLI backup/restore on Actions",
     "Actions run evidence counts/hash, or blocker named honestly",
     "replenish"),
    # Replenished 2027-01-01 after database-75fd6ae7577c QG pass
    # (blocker branch): Actions run owed by ci-watch push; census shrink.
    ("database", "Scripts bare-connect census shrink batch", 1, "light",
     "Migrate registered scripts bare-connects to sole entry, registry shrinks",
     "Census count down with per-file authority, guards pass",
     "replenish"),
    ("database", "Dual-engine Actions run evidence for CLI backup drill", 2, "heavy",
     "After ci-watch public push, workflow_dispatch dual-engine on recovery",
     "Run id + CLI_BACKUP_FULL_MANAGER_EVIDENCE counts/hash in log",
     "replenish"),
    # Replenished 2027-01-01 after database-b696517ebb52 QG pass.
    ("database", "Scripts bare-connect census shrink batch 2", 1, "light",
     "Next registered scripts migrate to sole entry, semantics preserved",
     "Census count down per-file authority, guards + real-DB regression pass",
     "replenish"),
    # Replenished 2027-01-01 after database-96c25808668c QG pass:
    # census still 71 registered calls; keep shrinking, buffer 2 deep.
    ("database", "Scripts bare-connect census shrink batch 3", 1, "light",
     "Next registered scripts migrate to sole entry, semantics preserved",
     "Census count down per-file authority, guards + real-DB regression pass",
     "replenish"),
    ("database", "Scripts bare-connect census shrink batch 4", 2, "light",
     "Following registered scripts migrate or disposition with reason",
     "Census count down or per-file exemption evidence, guards pass",
     "replenish"),
    # Replenished 2027-01-01 after database-abf407fa497e QG pass:
    # census 46 registered calls, verify category zero; acceptance
    # (3 files/7 calls) then ops drill (2 files/14 calls), buffer 2.
    ("database", "Scripts bare-connect census shrink batch 5", 1, "light",
     "Acceptance scripts migrate to sole entry or disposition with reason",
     "Census count down or per-file exemption evidence, guards + "
     "real-DB regression pass",
     "replenish"),
    ("database", "Scripts bare-connect census shrink batch 6", 2, "light",
     "Ops drill scripts migrate to sole entry or disposition with reason",
     "Census count down or per-file exemption evidence, guards + "
     "real-DB regression pass",
     "replenish"),
    # Replenished 2027-01-01 after database-63c395c53b0f QG pass:
    # census 27 registered calls; forensic-probe (5 files/11 calls)
    # then bench (4 files/5 calls), buffer 2 deep. Entry-body,
    # drill-exemption and WAL/cross-tree drill faces are terminal
    # dispositions, not migration targets.
    ("database", "Scripts bare-connect census shrink batch 7", 1, "light",
     "Forensic-probe scripts migrate readonly faces to sole entry "
     "where evidence integrity allows, else disposition with reason",
     "Census count down or per-file exemption evidence, guards + "
     "real-DB regression pass",
     "replenish"),
    ("database", "Scripts bare-connect census shrink batch 8", 2, "light",
     "Bench scripts migrate or disposition raw-ceiling faces with "
     "reason",
     "Census count down or per-file exemption evidence, guards + "
     "real-DB regression pass",
     "replenish"),
    # Replenished 2027-01-01 database batch8 QG pass, buffer empty:
    # census 14 remaining are terminal dispositions; audit each and
    # close the census, then scripts verify-engine registration.
    ("database", "Bare-connect census terminal disposition audit", 1, "light",
     "Verify each of 14 remaining registered bare connects is a "
     "terminal disposition with reason, migrate any that is not",
     "Per-call disposition evidence, guards + real-DB regression pass",
     "replenish"),
    ("database", "Scripts verify-engine registration", 2, "light",
     "Register scripts verify-script SQLAlchemy engines into sole "
     "connection discipline or disposition with reason",
     "Registry exact-set guard pass, no second authority",
     "replenish"),
    # Replenished 2027-01-01 after database-8eb2e562ad4d QG pass,
    # buffer empty: full backup e2e was NOT_VERIFIED locally in
    # batch5/6, Actions evidence closes it; then ORM drift zero-ops.
    ("database", "Full backup/restore e2e Actions evidence", 1, "heavy",
     "Run full backup/restore e2e on Actions, close local "
     "NOT_VERIFIED from census batches",
     "Actions run success + restore hash evidence, QG pass",
     "replenish"),
    ("database", "ORM drift autogenerate zero-ops regression", 2, "light",
     "Alembic autogenerate against head yields zero operations, "
     "exact exceptions pinned",
     "Zero-ops evidence + negative control, guards pass",
     "replenish"),
    # Replenished 2027-01-01 after database-7074d72ee0a9 QG pass
    # (backup e2e run 53182409891 success): named NOT_VERIFIED debts.
    ("database", "Acceptance backup migration/routes-diff re-aim", 1, "heavy",
     "Re-aim stale account-tree contract faces to current loopback "
     "local-session owner contract, run on Actions",
     "Actions success + restore hash evidence, QG pass",
     "replenish"),
    ("database", "Cross-version backup restore archive face", 2, "heavy",
     "Provide 0.1.0 dist archive or disposition cross-version "
     "restore face with evidence, no fake green",
     "Actions evidence or pinned disposition, QG pass",
     "replenish"),
    # Replenished 2027-01-01 database-9c0298df9aba pinned
    # disposition (no 0.1.0 archive/buildable source; seed
    # contract stale), buffer empty: remaining acceptance
    # backup faces not in any workflow.
    ("database", "Backup scale bench + CLI restore e2e Actions face",
     1, "heavy",
     "Wire backup_scale_bench.py and cli_backup_restore_e2e.py "
     "into backup-restore-e2e or disposition each with reason, "
     "no fake green",
     "Actions success + hash/scale evidence lines or pinned "
     "disposition, guard + runbook same batch, QG pass",
     "replenish"),
    # Replenished 2027-01-01 database-d43c8b7e0e27 buffer empty:
    # remaining heavy database acceptance face not in any workflow.
    ("database", "Session scale baseline Actions face", 1, "heavy",
     "Wire session_scale_baseline.py (1000 sessions/500k rows "
     "pagination+FTS search) into Actions or disposition with "
     "reason, no fake green",
     "Actions success + latency/scale evidence lines or pinned "
     "disposition, guard + docs same batch, QG pass",
     "replenish"),
    # Replenished 2027-01-01 database-90ba6bd17436 QG pass
    # (session scale run 53242175386 success), buffer empty:
    # guard NameError at HEAD (fix in worktree, protect it) +
    # remaining H NOT_VERIFIED terminal audit.
    ("database", "Session scale guard fix commit + guard evidence", 1, "light",
     "Commit the worktree guard fix (script undefined in "
     "test_gateway_search_bounded_fetch_pinned at HEAD) after "
     "checking owner, guard tests green, no other-line files swept",
     "Guard tests pass at pushed SHA + session-scale workflow "
     "still green or pinned disposition, QG pass",
     "replenish"),
    ("database", "H NOT_VERIFIED terminal audit", 2, "light",
     "Audit remaining database NOT_VERIFIED items (cross-version "
     "unlock conditions, full script e2e, CI terminals) and "
     "disposition each with evidence, no fake green",
     "Per-item evidence or pinned disposition + guard, QG pass",
     "replenish"),
    # Replenished 2027-01-01 QG pass H NOT_VERIFIED audit
    # 59630758c, buffer empty: audit remaining live debts.
    ("database", "PG concurrency drill Actions face", 1, "heavy",
     "Run concurrent-write hash-set drill against CI Postgres "
     "service, evidence line, no SQLite claim quoted as PG",
     "Actions success + hash-set equality evidence, guard same "
     "batch, QG pass",
     "replenish"),
    ("database", "Operator scripts e2e Actions wiring batch 1", 2, "heavy",
     "Wire pinned operator/forensic/bench scripts (audit item 2) "
     "into Actions faces or disposition each, no fake green",
     "Actions success + evidence lines or pinned disposition, "
     "audit doc updated same batch, QG pass",
     "replenish"),
    # Replenished 2027-01-01 database-f93d236e8785 batch 1 wired
    # six of ten pinned scripts; buffer must stay 2 deep with the
    # remaining four per-script dispositions (audit item 2).
    ("database", "Operator scripts e2e Actions wiring batch 2", 1, "heavy",
     "Re-aim audit_traceability_e2e to owner/employee scope and "
     "usage_ledger_reconciliation to owner contract + Actions "
     "Ollama service or stub provider, wire both into "
     "operator-scripts-e2e or disposition each, no fake green",
     "Actions success + evidence lines or pinned disposition, "
     "audit doc + guard same batch, QG pass",
     "replenish"),
    ("database", "Operator scripts e2e Actions wiring batch 3", 2, "heavy",
     "local_attack_surface_e2e windows-runner face (DACL/named-"
     "pipe core, owner re-aim) and measure_coldstart_fsync "
     "target-filesystem recorded run or pinned disposition, "
     "no Linux-partial or CI-overlay fake green",
     "Actions/recorded-run evidence or pinned disposition, "
     "audit doc + guard same batch, QG pass",
     "replenish"),
    # Replenished 2027-01-02 database batch3 QG pass
    # (windows run 53270172302 success 85/85), buffer empty:
    # named remaining H debts.
    ("database", "Session mount concurrency p95 margin hardening", 1, "heavy",
     "Mount concurrency p95 margin vs 2000ms gate is thin "
     "(1387/1883 pass, 2669 fluctuation); root-cause and "
     "harden mount path, no gate lowering, no rerun-as-fix",
     "Actions success + p95 evidence with margin, guard same "
     "batch, QG pass",
     "replenish"),
    ("database", "Cross-version backup unlock recheck", 2, "light",
     "Recheck 0.1.0 archive/tags/releases for cross-version "
     "restore unlock; wire only if all four conditions met, "
     "else keep pinned disposition with evidence",
     "Evidence or pinned disposition + guard, QG pass",
     "replenish"),
    # Replenished 2027-01-02 database queue empty (done 38,
    # audit starved_after_delivery): session-list first-screen
    # p95 margin is the thinnest remaining row.
    ("database", "Session list first-screen p95 margin hardening",
     1, "heavy",
     "Session list p95 1310/1371ms vs 2000ms gate at 1000 "
     "sessions/500k rows; root-cause per-request work and "
     "harden list path, no gate lowering, no rerun-as-fix",
     "Actions success + list p95 evidence with margin, guard "
     "same batch, QG pass",
     "replenish"),
    ("database", "Session mount residual runner-fluctuation margin",
     2, "heavy",
     "Mount p95 residual after batch3 judged-transport fix; "
     "slow-runner fluctuation (2979ms at 1.7x runner) margin "
     "from less per-read work only, no gate lowering",
     "Actions success + mount p95 evidence with margin, guard "
     "same batch, QG pass",
     "replenish"),
    # Replenished 2027-01-02 database mount residual QG pass
    # (run 53280147207 mount p95 920.7ms): thinnest rows now
    # single-char search degrade + terminal audit refresh.
    ("database", "Session search single-char degrade p95 margin",
     1, "heavy",
     "Single-char search p95 836.3ms run 53280147207; root-cause "
     "degrade path per-request work, harden margin, no gate "
     "lowering, no rerun-as-fix",
     "Actions success + search p95 evidence with margin, guard "
     "same batch, QG pass",
     "replenish"),
    ("database", "Database NOT_VERIFIED terminal re-audit refresh",
     2, "light",
     "Refresh terminal audit after operator batches/PG/session "
     "scale faces; cross-version pinned + whole-CI owed honest",
     "Audit doc + guard, QG pass",
     "replenish"),
    # Replenished 2027-01-02 database search scan claimed
    # (database-bf299929edce), buffer upcoming empty: deep-offset
    # scan + multi-owner merged search are the unmeasured faces
    # of the same degrade path.
    ("database", "Session search deep-offset and merged-owner margin",
     1, "heavy",
     "Measure/harden scan deep-offset page and multi-owner "
     "merged search per-request work at 500k rows; no gate "
     "lowering, no rerun-as-fix",
     "Actions success + p95 evidence with margin, guard "
     "same batch, QG pass",
     "replenish"),
    # Replenished 2027-01-02 deep-offset QG pass (run 53287164377):
    # mount concurrency p95 1916.4ms vs 2000 gate is the thinnest
    # margin left in session-scale evidence; harden per-read work.
    ("database", "Session mount concurrency p95 margin second pass",
     1, "heavy",
     "Mount p95 1916.4ms run 53287164377 thin vs 2000 gate; "
     "reduce per-read work, no gate lowering, no rerun-as-fix",
     "Actions success + mount p95 evidence with margin, guard "
     "same batch, QG pass",
     "replenish"),
    # Replenished 2027-01-02 mount second pass QG pass (run
    # 53290491133 mount p95 1314.2ms): thinnest rows now index
    # deep pagination 856.6ms + single-char degrade ~789ms.
    ("database", "Session search index deep-pagination p95 margin",
     1, "heavy",
     "Index deep pagination p95 856.6ms and single-char degrade "
     "789.7ms run 53290491133; root-cause per-request work, "
     "harden margin, no gate lowering, no rerun-as-fix",
     "Actions success + search p95 evidence with margin, guard "
     "same batch, QG pass",
     "replenish"),
    ("database", "Database terminal audit refresh after mount pass",
     2, "light",
     "Refresh NOT_VERIFIED terminal audit after mount/search "
     "margin passes; cross-version pinned + whole-CI owed honest",
     "Audit doc + guard, QG pass",
     "replenish"),
    # Replenished 2027-01-02 deep-pagination QG pass (run
    # 53294935773 deep p95 239.5ms, single-char 289.4ms):
    # mount concurrency p95 1732.4ms that run is again the
    # thinnest margin vs the 2000ms gate.
    ("database", "Session mount concurrency p95 margin third pass",
     1, "heavy",
     "Mount p95 1732.4ms run 53294935773 thin vs 2000 gate; "
     "root-cause per-read work, no gate lowering, no rerun-as-fix",
     "Actions success + mount p95 evidence with margin, guard "
     "same batch, QG pass",
     "replenish"),
    ("database", "Database terminal audit refresh after deep pass",
     2, "light",
     "Refresh NOT_VERIFIED terminal audit after deep-pagination "
     "margin pass; cross-version pinned + whole-CI owed honest",
     "Audit doc + guard, QG pass",
     "replenish"),
    # Replenished 2027-01-02 mount third QG pass (run
    # 53298313188 mount p95 1266.7ms, slow_count=0): steady
    # p95 all <1300ms; cold list_warmup 2291.2ms disclosed.
    ("database", "Database terminal audit refresh after mount third",
     1, "light",
     "Refresh NOT_VERIFIED terminal audit after mount third "
     "margin pass; cross-version pinned + whole-CI owed honest",
     "Audit doc + guard, QG pass",
     "replenish"),
    ("database", "Session cold warmup margin investigation",
     2, "heavy",
     "Cold list_warmup 2291.2ms run 53298313188 disclosed; "
     "root-cause cold path, no gate lowering, no rerun-as-fix",
     "Actions success + warmup evidence, guard same batch, QG pass",
     "replenish"),
    # Replenished 2027-01-02 cold warmup QG pass (run
    # 53301511118 list_warmup 826.4ms, slow_count=0): remaining
    # disclosed cold costs mount_warmup 1717.6ms + chat_step
    # 2719.6ms; terminal audit still names cold warmup pending.
    ("database", "Database terminal audit refresh after cold warmup",
     1, "light",
     "Refresh NOT_VERIFIED terminal audit after cold warmup "
     "pass run 53301511118; cross-version pinned + whole-CI "
     "owed honest",
     "Audit doc + guard, QG pass",
     "replenish"),
    ("database", "Session mount warmup cold margin investigation",
     2, "heavy",
     "Cold mount_warmup 1717.6ms + chat_step 2719.6ms run "
     "53301511118 disclosed; root-cause cold mount path, no "
     "gate lowering, no rerun-as-fix",
     "Actions success + warmup evidence, guard same batch, QG pass",
     "replenish"),
    ("database", "Database terminal audit refresh after mount warmup",
     1, "light",
     "Refresh NOT_VERIFIED terminal audit after mount warmup "
     "pass run 53303764871 mount_warmup 1277.2ms; cross-version "
     "pinned + whole-CI owed honest",
     "Audit doc + guard, QG pass",
     "replenish"),
    ("database", "Session chat step cold margin investigation",
     2, "heavy",
     "chat_step 1847.3ms run 53303764871 still highest cold "
     "step disclosed; root-cause cold chat path, no gate "
     "lowering, no rerun-as-fix",
     "Actions success + warmup evidence, guard same batch, QG pass",
     "replenish"),
    # Replenished 2027-01-02 chat step double-low QG pass (run
    # 53311418224 chat_step 352.0ms list_warmup 492.9ms,
    # database done55 queue empty): mount_warmup 1167.4ms is
    # now the highest disclosed cold cost vs the 2000ms gate
    # (steady mount p95 971.0ms that run).
    ("database", "Session mount warmup cold margin second pass",
     1, "heavy",
     "Cold mount_warmup 1167.4ms run 53311418224 disclosed; "
     "root-cause cold mount path, no gate lowering, no cost "
     "moving into chat/list double-low, no rerun-as-fix",
     "Actions success + mount/chat/list warmup evidence, "
     "guard same batch, QG pass",
     "replenish"),
    ("database", "Database terminal audit refresh after mount warmup second",
     2, "light",
     "Refresh NOT_VERIFIED terminal audit after mount warmup "
     "second pass; cross-version 0/4 pinned + whole-CI owed "
     "honest, seven-debt not claimed",
     "Audit doc + guard, QG pass",
     "replenish"),
    # Replenished 2027-01-02 database done57 queue empty (mount
    # warmup second + audit QG pass, run 53314108802):
    # tantivy_build_ms=251122 cold rebuild is the largest
    # disclosed cold cost left in session-scale evidence.
    ("database", "Session tantivy cold-build margin",
     1, "heavy",
     "Cold tantivy rebuild 251122ms at 500k rows run "
     "53314108802 disclosed; root-cause and bounded "
     "optimisation (incremental/persistence reuse/background "
     "warmup not blocking first screen), semantics and gate "
     "unchanged, no rerun-as-fix",
     "Actions session-scale success + tantivy_build_ms "
     "evidence with margin, guard same batch, QG pass",
     "replenish"),
    ("database", "Database terminal audit refresh after tantivy cold pass",
     2, "light",
     "Refresh NOT_VERIFIED terminal audit after tantivy "
     "cold-build pass; cross-version 0/4 pinned + whole-CI "
     "owed honest, seven-debt not claimed",
     "Audit doc + guard, QG pass",
     "replenish"),
    # Replenished 2027-01-02 database done59 queue empty
    # (tantivy cold + audit QG pass, run 53317326507):
    # residual tantivy_build_ms=144619.1 is still the largest
    # disclosed cold cost; second-round margin.
    ("database", "Session tantivy cold-build margin second pass",
     1, "heavy",
     "Residual cold tantivy rebuild 144619.1ms at 500k rows "
     "run 53317326507 disclosed; root-cause decomposition "
     "(incremental persistence reuse/watermark/rebuild "
     "triggers) and bounded optimisation, semantics and "
     "2000ms gate unchanged, no rerun-as-fix",
     "Actions session-scale success + tantivy_build_ms "
     "evidence with margin, guard same batch, QG pass",
     "replenish"),
    ("database", "Database terminal audit refresh after tantivy second pass",
     2, "light",
     "Refresh NOT_VERIFIED terminal audit after tantivy "
     "cold-build second pass; cross-version 0/4 pinned + "
     "whole-CI owed honest, seven-debt not claimed",
     "Audit doc + guard, QG pass",
     "replenish"),
    # Replenished 2027-01-02 database done61 queue empty
    # (tantivy second + audit QG pass, run 53318820989):
    # list_warmup_ms=1929.1 bg_status=pending nears the
    # 2000ms gate; next thinnest disclosed cold margin.
    ("database", "Session list warmup cold margin",
     1, "heavy",
     "Cold list_warmup 1929.1ms bg pending run 53318820989 "
     "disclosed near 2000ms gate; root-cause decomposition "
     "and bounded fix, semantics unchanged, no cost moving "
     "into chat_step/mount_warmup double-low, gate never "
     "lowered, no rerun-as-fix",
     "Actions session-scale success + list/chat/mount "
     "warmup evidence, guard same batch, QG pass",
     "replenish"),
    ("database", "Database terminal audit refresh after list warmup",
     2, "light",
     "Refresh NOT_VERIFIED terminal audit after list warmup "
     "margin pass; cross-version 0/4 pinned + whole-CI owed "
     "honest, seven-debt not claimed",
     "Audit doc + guard, QG pass",
     "replenish"),
    # Replenished 2027-01-02 database done63 queue empty
    # (audit refresh 3cf2dea46 QG pass, run 53320641205):
    # residual tantivy_build_ms=30344.1 is still the largest
    # disclosed cold cost; titles participant judgement is
    # the smaller disclosed residual (titles 155.4ms/50 local
    # decomposition, database-0fdfe311e9cc), so the tantivy
    # residual is taken first, third pass.
    ("database", "Session tantivy cold-build margin third pass",
     1, "heavy",
     "Residual cold tantivy rebuild 30344.1ms at 500k rows "
     "run 53320641205 disclosed; root-cause decomposition "
     "and bounded optimisation, semantics and 2000ms gate "
     "unchanged, no cost moving, no rerun-as-fix",
     "Actions session-scale success + tantivy_build_ms "
     "evidence with margin, guard same batch, QG pass",
     "replenish"),
    ("database", "Database terminal audit refresh after tantivy third pass",
     2, "light",
     "Refresh NOT_VERIFIED terminal audit after tantivy "
     "cold-build third pass; cross-version 0/4 pinned + "
     "whole-CI owed honest, seven-debt not claimed",
     "Audit doc + guard, QG pass",
     "replenish"),
    # Replenished 2027-01-02 database done65 queue empty
    # (audit refresh b0055835c QG pass, runs 53321810507 /
    # 53322501751 tantivy_build_ms 50895.9 -> 45937.4,
    # absolute margin vs 30344.1 NOT proven): titles
    # participant judgement is the next disclosed residual
    # (titles 155.4ms/50 local decomposition,
    # database-0fdfe311e9cc).
    ("database", "Session titles participant judgement cold margin",
     1, "heavy",
     "Titles participant judgement residual disclosed after "
     "tantivy third pass (titles 155.4ms/50 local); root-cause "
     "decomposition and bounded fix, semantics and 2000ms "
     "gate unchanged, no cost moving, no rerun-as-fix, "
     "absolute tantivy margin vs 30344.1 not claimed",
     "Actions session-scale success + list/titles warmup "
     "evidence, guard same batch, QG pass",
     "replenish"),
    ("database",
     "Database terminal audit refresh after titles participant pass",
     2, "light",
     "Refresh NOT_VERIFIED terminal audit after titles "
     "participant judgement pass; cross-version 0/4 pinned + "
     "whole-CI owed honest, seven-debt not claimed",
     "Audit doc + guard, QG pass",
     "replenish"),
    # Replenished 2027-01-01 reliability pending empty (litellm task
    # awaiting QG): probe-proven preview watchdog reschedule death.
    ("reliability", "Preview watchdog reschedule failure fallback", 1, "light",
     "Timer-start failure in tick self-reschedule must not kill idle "
     "reaping silently; fall back to legacy loop, no fake pending",
     "Probe before/after + regression tests pass, ruff F,E9 clean",
     "route"),
    # Replenished 2027-01-01 sbom buffer empty after github-mcp
    # QG pass: 714 winner queue remaining named faces, buffer 2 deep.
    ("sbom", "179/714 OSS ledger winner batch 2: identity/secrets faces", 1, "heavy",
     "keycloak-authentik choose-one + infisical whole official set, licence first",
     "Five conditions + QG pass per project, loser/restricted not installed",
     "replenish"),
    ("sbom", "179/714 OSS ledger winner batch 3: backup/data faces", 2, "heavy",
     "restic-rclone choose-one + polars whole official set +配套 same batch",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch2 QG pass claimed batch3,
    # buffer empty: next 714 winner faces, buffer 1 deep.
    ("sbom", "179/714 OSS ledger winner batch 4: document faces", 2, "heavy",
     "docling-markitdown choose-one whole official set +配套 same batch",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch3 QG pass claimed batch4,
    # buffer empty: next 714 winner faces, buffer 1 deep.
    ("sbom", "179/714 OSS ledger winner batch 5: storage/messaging faces", 2, "heavy",
     "minio + nats-py whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch5 QG pass, buffer empty:
    # next 714 winner faces, buffer 2 deep.
    ("sbom", "179/714 OSS ledger winner batch 6: observability faces", 2, "heavy",
     "prometheus + langfuse whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    ("sbom", "179/714 OSS ledger winner batch 7: queue faces", 2, "heavy",
     "pika-kafka-python choose-one whole official set +配套 same batch",
     "Five conditions + QG pass per project, loser not installed",
     "replenish"),
    # Replenished 2027-01-01 sbom batch6 QG pass claimed batch7,
    # buffer upcoming empty: next 714 class-2 faces.
    ("sbom", "179/714 OSS ledger winner batch 8: notify/cache faces", 2, "heavy",
     "ntfy + valkey whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch8 claimed, buffer
    # upcoming empty: next 714 winner face (security scan).
    ("sbom", "179/714 OSS ledger winner batch 9: security-scan faces", 2, "heavy",
     "gitleaks + trivy whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch9 claimed, buffer
    # upcoming empty: next 714 winner face (agent eval).
    ("sbom", "179/714 OSS ledger winner batch 10: eval faces", 2, "heavy",
     "deepeval + promptfoo whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch10 claimed, buffer
    # upcoming empty: next 714 winner faces (code intelligence).
    ("sbom", "179/714 OSS ledger winner batch 11: code-intel faces", 2, "heavy",
     "codegraph + context7 whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch11 claimed, buffer
    # upcoming empty. QG batch11 review corrected the seed:
    # crawl4ai already lost face 7 and was deleted, docling
    # already closed in batch 4; next real winner faces are
    # the memory division graphiti + hindsight (mem0 face).
    ("sbom", "179/714 OSS ledger winner batch 12: content faces", 2, "heavy",
     "graphiti + hindsight whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # QG batch11 review: buffer upcoming empty after batch12,
    # seed batch 13 so delivery replenishes without starving.
    ("sbom", "179/714 OSS ledger winner batch 13: chart/cdp faces", 2, "heavy",
     "altair + cdp-use whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch13 claimed, buffer
    # upcoming empty: next 714 winner faces (python lint/type
    # division ruff + ty, mypy already in tools-verify).
    ("sbom", "179/714 OSS ledger winner batch 14: lint/type faces", 2, "heavy",
     "ruff + ty whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch14 claimed, buffer
    # upcoming empty: next 714 winner faces (frontend
    # lint/format division biome + oxc, both class-1 presets
    # with status exits/entries already in place).
    ("sbom", "179/714 OSS ledger winner batch 15: frontend lint faces", 2, "heavy",
     "biome + oxc whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch15 claimed, buffer
    # upcoming empty: next 714 winner faces (frontend
    # bundler division esbuild + rolldown, vite already the
    # build authority, both class-1 presets with status
    # exits/entries already in place).
    ("sbom", "179/714 OSS ledger winner batch 16: frontend bundler faces", 2, "heavy",
     "esbuild + rolldown whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch16 claimed, buffer
    # upcoming empty: next 714 winner faces (toolchain
    # authorities vite + uv, vite already the frontend
    # build authority, uv class-1 preset with status
    # exit/entry already in place).
    ("sbom", "179/714 OSS ledger winner batch 17: toolchain authority faces", 2, "heavy",
     "vite + uv whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch17 claimed, buffer
    # upcoming empty: next 714 winner faces (data engine
    # division polars + duckdb, both class-1, polars preset
    # and duckdb already delivered, division to prove).
    ("sbom", "179/714 OSS ledger winner batch 18: data engine faces", 2, "heavy",
     "polars + duckdb whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch18 claimed, buffer
    # upcoming empty: next 714 winner faces (agent graph /
    # tracing division langgraph + langfuse, both class-1,
    # langfuse preset already in place, division to prove).
    ("sbom", "179/714 OSS ledger winner batch 19: agent graph/tracing faces", 2, "heavy",
     "langgraph + langfuse whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch19 claimed, buffer
    # upcoming empty: next 714 winner faces (durable workflow /
    # typed messaging division temporal + faststream, both
    # class-1, faststream preset already in place, DBOS durable
    # face already delivered, division to prove).
    ("sbom", "179/714 OSS ledger winner batch 20: durable/messaging faces", 2, "heavy",
     "temporal + faststream whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch20 claimed, buffer
    # upcoming empty: next 714 winner faces (realtime voice
    # division pipecat + livekit-agents, both class-1,
    # sherpa-onnx/funasr voice faces already delivered,
    # division to prove).
    ("sbom", "179/714 OSS ledger winner batch 21: realtime voice faces", 2, "heavy",
     "pipecat + livekit-agents whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # QG batch21 review corrected the seed: nats-py (batch5)
    # + kafka-python (batch7) already delivered/QG-passed, so
    # that seed was a duplicate. Next 714 winner faces are
    # local inference division ollama + llama.cpp, both
    # class-1 MIT with status entries already in place,
    # division to prove, no second model authority.
    ("sbom", "179/714 OSS ledger winner batch 22: local inference faces", 2, "heavy",
     "ollama + llama.cpp whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch22 claimed, buffer
    # upcoming empty: next 714 winner faces (3d frontend
    # division threejs + r3f, both class-1 MIT, three
    # already shipped lazy-chunk engine, r3f React renderer
    # preset to prove, division/no-second-engine to prove;
    # duplicate-checked: nats/kafka batches 5/7 and
    # ollama/llama.cpp batch22 already done).
    ("sbom", "179/714 OSS ledger winner batch 23: 3d frontend faces", 2, "heavy",
     "threejs + r3f whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch23 claimed, buffer
    # upcoming empty: next 714 winner faces (runtime/solver
    # division deno + ortools, both class-1 preset with
    # status entries already in place, node stays JS runtime
    # authority, no second runtime/solver authority;
    # duplicate-checked: threejs/r3f batch23 and earlier
    # batches 1-22 faces already done).
    ("sbom", "179/714 OSS ledger winner batch 24: runtime/solver faces", 2, "heavy",
     "deno + ortools whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # QG batch24 review corrected the seed: crawl4ai lost
    # face 7 to Scrapling and its preset/entry were deleted,
    # graphify already shipped sole code-graph authority
    # (batch11), so that seed was a deleted-loser duplicate.
    # Next 714 winner faces are eval/STT-fallback division
    # opik + whisper-cpp, both class-1 with status entries
    # already in place, opik local heuristic metrics sole
    # authority, faster-whisper stays sole shipped STT,
    # division/no-second-authority to prove.
    ("sbom", "179/714 OSS ledger winner batch 25: eval/stt-fallback faces", 2, "heavy",
     "opik + whisper-cpp whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-01 sbom batch25 claimed, buffer
    # upcoming empty: next 714 winner faces (desktop/mesh
    # division tauri + netbird, both class-1, no status
    # entry yet, division/no-second-shell-or-mesh-authority
    # to prove; duplicate-checked: crawl4ai face7 loser
    # deleted and graphify batch11 shipped -- neither
    # reseeded -- and batches 1-25 faces already done).
    ("sbom", "179/714 OSS ledger winner batch 26: desktop/mesh faces", 2, "heavy",
     "tauri + netbird whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # QG-corrected 2027-01-02 batch27 seed: rclone+restic was
    # a duplicate -- restic delivered batch3 (run 53176970742,
    # restic-check entry), rclone batch3 choose-one loser
    # registered not-installed (second sync/backup authority).
    # Corrected to not-yet-batched faces google-workspace-cli
    # (class-1, Apache-2.0, gws binary connect-apps face, no
    # whole POC yet) + spec-kit (class-2 declared specify_cli,
    # no whole POC yet); division/no-second-authority to prove.
    ("sbom", "179/714 OSS ledger winner batch 27: connect-apps/spec faces", 2, "heavy",
     "google-workspace-cli + spec-kit whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch27 claimed, buffer
    # upcoming empty: next 714 class-2 faces msgspec +
    # aiofiles (both class-2, no registry/status entry yet,
    # division vs pydantic/json and sync pathlib authority
    # to prove; duplicate-checked: batches 1-27 faces done,
    # rclone batch3 loser and restic batch3 delivered --
    # neither reseeded).
    ("sbom", "179/714 OSS ledger winner batch 28: serialization/async-io faces", 2, "heavy",
     "msgspec + aiofiles whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch28 claimed, buffer
    # upcoming empty: next 714 class-2 faces a2ui + ag-ui
    # (both class-2 agent-UI protocols, no registry/status
    # entry yet, division vs workbench sole UI authority
    # to prove; duplicate-checked: batches 1-28 faces
    # done, msgspec class-3/aiofiles class-2 batch28 --
    # neither reseeded).
    ("sbom", "179/714 OSS ledger winner batch 29: agent-ui protocol faces", 2, "heavy",
     "a2ui + ag-ui whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch29 claimed, buffer
    # upcoming empty: next 714 class-2 faces assistant-ui
    # + anarlog (both class-2, no registry/status entry
    # yet, division vs workbench sole UI authority to
    # prove; duplicate-checked: batches 1-29 faces done,
    # a2ui/ag-ui class-2 batch29 -- neither reseeded).
    ("sbom", "179/714 OSS ledger winner batch 30: chat-ui/log faces", 2, "heavy",
     "assistant-ui + anarlog whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch30 claimed, buffer
    # upcoming empty: next 714 class-2 faces astryx + caddy
    # (both class-2, no registry/status entry yet, division
    # vs workbench sole UI / shipped server authority to
    # prove; duplicate-checked: batches 1-30 faces done,
    # assistant-ui/anarlog class-2 batch30 -- neither
    # reseeded; argon2-cffi/astral already registered
    # declared, skipped).
    ("sbom", "179/714 OSS ledger winner batch 31: design-system/server faces", 2, "heavy",
     "astryx + caddy whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch31 claimed, buffer
    # upcoming empty: next 714 class-2 faces caveman +
    # conductor (both class-2, no registry/status entry
    # yet, division vs shipped authorities to prove;
    # duplicate-checked: batches 1-31 faces done,
    # astryx/caddy class-2 batch31 -- neither reseeded;
    # cbor2 already registered declared and
    # cloudflare/security-audit-skill already installed
    # as repo skill, skipped).
    ("sbom", "179/714 OSS ledger winner batch 32: skills/workflow faces", 2, "heavy",
     "caveman + conductor whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch32 claimed, buffer
    # upcoming empty: next 714 class-2 faces excalidraw +
    # geopy (both class-2, no registry/status entry yet,
    # division vs shipped authorities to prove;
    # duplicate-checked: batches 1-32 faces done,
    # caveman/conductor class-2 batch32 -- neither
    # reseeded; cron-descriptor/cua/deepdiff/distro/
    # dnspython/e2b/emoji/faker/fast-depends/filetype/
    # flashtext/fonttools/ftfy/geographiclib already
    # registered declared or status entry, skipped).
    ("sbom", "179/714 OSS ledger winner batch 33: whiteboard/geo faces", 2, "heavy",
     "excalidraw + geopy whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch33 claimed, buffer
    # upcoming empty: next 714 class-2 faces google/skills
    # + home-assistant (both class-2, no registry/status
    # entry yet, division vs shipped authorities to prove;
    # duplicate-checked: batches 1-33 faces done,
    # excalidraw/geopy class-2 batch33 -- neither
    # reseeded; glom/hijridate/holidays already registered
    # declared, skipped).
    ("sbom", "179/714 OSS ledger winner batch 34: skills/home faces", 2, "heavy",
     "google/skills + home-assistant whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch34 claimed, buffer
    # upcoming empty: next 714 class-2 faces last30days +
    # leaflet (both class-2, no registry/status entry yet,
    # division vs shipped authorities to prove;
    # duplicate-checked: batches 1-34 faces done,
    # google/skills/home-assistant class-2 batch34 --
    # neither reseeded; horizon/hyperframes already status
    # entry, hot-skills-fourteen is a collection entry not
    # a single repo, humanize/inflect/intervaltree/jaconv/
    # jellyfish/jieba/jmespath/jsonpatch/langcodes already
    # registered declared, skipped).
    ("sbom", "179/714 OSS ledger winner batch 35: research/map faces", 2, "heavy",
     "last30days + leaflet whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch35 claimed, buffer
    # upcoming empty: next 714 class-2 faces loguru +
    # mermaid (both class-2, no registry/status entry yet,
    # division vs shipped authorities to prove;
    # duplicate-checked: batches 1-35 faces done,
    # last30days/leaflet class-2 batch35 -- neither
    # reseeded; lz4/msgpack/narwhals/natsort/networkx
    # already registered declared, skipped).
    ("sbom", "179/714 OSS ledger winner batch 36: log/diagram faces", 2, "heavy",
     "loguru + mermaid whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch36 claimed, buffer
    # upcoming empty: next 714 class-2 faces miniskydive +
    # obsidian-skills (both class-2, no registry/status
    # entry yet, division vs shipped authorities to
    # prove; duplicate-checked: batches 1-36 faces done,
    # loguru/mermaid class-2 batch36 -- neither reseeded;
    # open-code-review/pansalegrand no entry either but
    # queue order miniskydive/obsidian-skills first,
    # parse/pathvalidate/pint already registered declared,
    # ortools batch24 done, skipped).
    ("sbom", "179/714 OSS ledger winner batch 37: agent/skill faces", 2, "heavy",
     "miniskydive + obsidian-skills whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch37 claimed, buffer
    # upcoming empty: next 714 class-2 faces
    # open-code-review + pansalegrand (both class-2, no
    # registry/status entry yet, division vs shipped
    # authorities to prove; duplicate-checked: batches
    # 1-37 faces done, miniskydive/obsidian-skills
    # class-2 batch37 -- neither reseeded; parse/
    # pathvalidate/pint already registered declared,
    # skipped).
    ("sbom", "179/714 OSS ledger winner batch 38: review/agent faces", 2, "heavy",
     "open-code-review + pansalegrand whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch38 claimed, buffer
    # upcoming empty: next 714 class-2 faces pendulum +
    # pyinstrument (both class-2, no registry/status
    # entry yet, division vs shipped authorities to
    # prove; duplicate-checked: batches 1-38 faces done,
    # open-code-review/pansalegrand class-2 batch38 --
    # neither reseeded; parse/pathvalidate/phonenumbers/
    # pint/py3langid/pycryptodome/pygments already
    # registered declared, skipped).
    ("sbom", "179/714 OSS ledger winner batch 39: time/profile faces", 2, "heavy",
     "pendulum + pyinstrument whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch39 claimed, buffer
    # upcoming empty: next 714 class-2 faces textual +
    # watchdog (both class-2, no registry/status entry
    # yet, division vs shipped authorities to prove;
    # duplicate-checked: batches 1-39 faces done,
    # pendulum/pyinstrument class-2 batch39 -- neither
    # reseeded; pymongo/pypinyin/python-barcode/
    # python-ulid/pytimeparse2/rapidfuzz/ruamel-yaml/
    # send2trash/python-slugify/python-snappy already
    # registered declared, skipped).
    ("sbom", "179/714 OSS ledger winner batch 40: tui/watch faces", 2, "heavy",
     "textual + watchdog whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch40 claimed, buffer
    # upcoming empty: next 714 class-2 faces xmltodict +
    # stitch-skills (both class-2, no registry/status
    # entry yet, division vs shipped authorities to
    # prove; duplicate-checked: batches 1-40 faces done,
    # textual/watchdog class-2 batch40 -- neither
    # reseeded; thinkflowlab/tinycss2/tldextract/tqdm/
    # uniseg/uptime-kuma/utm/webcolors/xxhash/zstandard
    # already registered declared or deferred heavy,
    # skipped this batch; superset deferred heavy).
    ("sbom", "179/714 OSS ledger winner batch 41: xml/skill faces", 2, "heavy",
     "xmltodict + stitch-skills whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch41 claimed, buffer
    # upcoming empty: next 714 class-2 faces
    # cloudflare/security-audit-skill + uptime-kuma
    # (both class-2, no registry/status entry yet,
    # division vs shipped authorities to prove;
    # duplicate-checked: batches 1-41 faces done,
    # xmltodict/stitch-skills class-2 batch41 --
    # neither reseeded; superset deferred heavy,
    # hot-skills-fourteen collection entry not a
    # single repo, thinkflowlab identity unverified,
    # skipped this batch).
    ("sbom", "179/714 OSS ledger winner batch 42: audit/monitor faces", 2, "heavy",
     "security-audit-skill + uptime-kuma whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch42 claimed, buffer
    # upcoming empty: next 714 class-2 faces utm +
    # webcolors (both class-2 declared in registry, no
    # whole POC/status entry yet, division vs shipped
    # utm_convert/geo and render authorities to prove;
    # duplicate-checked: batches 1-42 faces done,
    # security-audit-skill/uptime-kuma class-2 batch42
    # -- neither reseeded; superset deferred heavy,
    # thinkflowlab identity unverified, skipped).
    ("sbom", "179/714 OSS ledger winner batch 43: geo/color faces", 2, "heavy",
     "utm + webcolors whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    # Replenished 2027-01-02 sbom batch43 claimed, buffer
    # upcoming empty: next 714 class-2 faces xxhash +
    # zstandard (both class-2 declared in registry, no
    # whole POC/status entry yet, division vs shipped
    # hash/codec authorities to prove; duplicate-checked:
    # batches 1-43 faces done, utm/webcolors class-2
    # batch43 -- neither reseeded; superset deferred
    # heavy, thinkflowlab identity unverified, skipped).
    ("sbom", "179/714 OSS ledger winner batch 44: hash/codec faces", 2, "heavy",
     "xxhash + zstandard whole official set +配套 same batch, licence first",
     "Five conditions + QG pass per project, zero-deletion honest",
     "replenish"),
    ("reliability", "Preview manager singleton double-create race", 2, "light",
     "Concurrent first-use must create exactly one manager, no orphan",
     "Concurrency probe peak 1 + regression tests pass",
     "replenish"),
    # Hughes 2027-01-02 stage-acceptance order: meteorjson
    # (Trail of Bits patched orjson fork, transitive via
    # langgraph-sdk/langsmith/opik, src zero import) is
    # maintained only until 2027-05-31. Review BEFORE expiry:
    # upstream orjson fixed release? fork renewed? replace or
    # drop the transitive chain; never silently keep an
    # unmaintained fork of a Critical-CVE package.
    ("sbom", "meteorjson fork expiry review before 2027-05-31", 2, "light",
     "Before 2027-05-31: check orjson fixed release / meteorjson "
     "maintenance renewal / replacement; disposition recorded",
     "Evidence dated before expiry, locks+SBOM consistent, "
     "grype critical gate still armed, QG pass",
     "replenish"),
]


def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, timeout=30, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=DELETE")  # WAL forbidden: SIGBUS lesson
    conn.execute("PRAGMA busy_timeout=30000")
    # Registered entry body for its own DB (database-b0bff93a01df census):
    # stdlib-only by design, so it cannot import src.common entry; it
    # mirrors the same discipline inline instead of a second authority.
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA mmap_size=0")
    conn.executescript(SCHEMA)
    return conn


def _event(conn, task_id, kind, detail=""):
    conn.execute(
        "INSERT INTO events(ts, task_id, kind, detail) VALUES (?,?,?,?)",
        (time.time(), task_id, kind, detail))


def task_id(route, title) -> str:
    """Deterministic across processes (hash() is salted per process)."""
    digest = hashlib.sha256(f"{route}\0{title}".encode()).hexdigest()
    return f"{route}-{digest[:12]}"


def seed(conn) -> int:
    now = time.time()
    added = 0
    for route, title, prio, resource, goal, acc, pool in SEED:
        tid = task_id(route, title)
        # Pre-hashlib DBs carry salted-hash IDs; dedupe by (route,title)
        # so re-seeding never duplicates a live task under a new ID.
        if conn.execute("SELECT 1 FROM tasks WHERE route=? AND title=?",
                        (route, title)).fetchone():
            continue
        cur = conn.execute(
            "INSERT OR IGNORE INTO tasks(id,title,route,priority,goal,"
            "acceptance,resource,pool,created_at,updated_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            (tid, title, route, prio, goal, acc, resource, pool, now, now))
        added += cur.rowcount
    if added:
        _event(conn, None, "seed", f"{added} tasks seeded")
    return added


def _deps_done(conn, task) -> bool:
    for dep in json.loads(task["depends_on"]):
        row = conn.execute("SELECT status FROM tasks WHERE id=?",
                           (dep,)).fetchone()
        if row is None or row["status"] != "done":
            return False
    return True


def recover_expired(conn, now=None) -> list:
    now = time.time() if now is None else now
    rows = conn.execute(
        "SELECT id, owner FROM tasks WHERE status='running' "
        "AND lease_expires IS NOT NULL AND lease_expires < ?", (now,)).fetchall()
    recovered = []
    for row in rows:
        cur = conn.execute(
            "UPDATE tasks SET status='pending', owner=NULL, "
            "lease_expires=NULL, attempts=attempts+1, updated_at=? "
            "WHERE id=? AND status='running'", (now, row["id"]))
        if cur.rowcount == 1:
            recovered.append(row["id"])
            _event(conn, row["id"], "lease_recovered",
                   f"owner {row['owner']} lease expired; returned to pool")
    return recovered


def replenish(conn, route) -> int:
    """Keep the route buffer prepared: promote backlog tasks until
    BUFFER_TARGET pending tasks are ready (current + next + upcoming),
    so delivery never waits for someone to go looking for work."""
    pending = conn.execute(
        "SELECT COUNT(*) c FROM tasks WHERE route=? AND pool='route' "
        "AND status='pending'", (route,)).fetchone()["c"]
    need = BUFFER_TARGET - pending
    if need <= 0:
        return 0
    cur = conn.execute(
        "UPDATE tasks SET pool='route', updated_at=? WHERE id IN "
        "(SELECT id FROM tasks WHERE route=? AND pool='replenish' "
        "AND status='pending' ORDER BY priority, created_at LIMIT ?)",
        (time.time(), route, need))
    if cur.rowcount:
        _event(conn, None, "replenish",
               f"route {route}: {cur.rowcount} tasks promoted from backlog")
    return cur.rowcount


_APPROVAL_CONNS = {}


def _approval_conn(conn):
    """Approval DB sits beside the task DB (same .jarvis-autonomous)."""
    rows = conn.execute("PRAGMA database_list").fetchall()
    db_file = rows[0][2] if rows else ""
    path = (str(Path(db_file).parent / "approvals.db")
            if db_file else owner_approval.DEFAULT_DB)
    if path not in _APPROVAL_CONNS:
        _APPROVAL_CONNS[path] = owner_approval.connect(path)
        owner_approval.init(_APPROVAL_CONNS[path], actor="scheduler")
    return _APPROVAL_CONNS[path]


def claim(conn, route, owner, lease_seconds=DEFAULT_LEASE_SECONDS, now=None,
          execution="local"):
    """Atomically claim the next dependency-satisfied task for a route.

    execution="actions": heavy work runs on GitHub Actions runners, so
    the local heavy slot is not consumed (Hughes: heavy to Actions).
    The 3-route concurrency cap still applies either way."""
    now = time.time() if now is None else now
    conn.execute("BEGIN IMMEDIATE")
    try:
        task = _claim_locked(conn, route, owner, lease_seconds, now,
                             execution=execution)
        conn.execute("COMMIT")
        return task
    except Exception:
        conn.execute("ROLLBACK")
        raise


def _claim_locked(conn, route, owner, lease_seconds, now, execution="local"):
    """Claim body; caller must hold BEGIN IMMEDIATE. Heavy tasks are
    throttled to HEAVY_LOCAL_LIMIT concurrent local runners."""
    if True:
        recover_expired(conn, now)
        replenish(conn, route)
        candidates = conn.execute(
            "SELECT * FROM tasks WHERE route=? AND pool='route' "
            "AND status='pending' ORDER BY priority, created_at",
            (route,)).fetchall()
        running = conn.execute(
            "SELECT COUNT(*) c FROM tasks WHERE status='running'"
        ).fetchone()["c"]
        if running >= MAX_CONCURRENT_ROUTES:
            _event(conn, None, "resource_waiting",
                   f"route {route}: {running} routes executing "
                   f"(limit {MAX_CONCURRENT_ROUTES}); task stays ready")
            return None
        heavy_running = conn.execute(
            "SELECT COUNT(*) c FROM tasks WHERE status='running' "
            "AND resource='heavy'").fetchone()["c"]
        for cand in candidates:
            if not _deps_done(conn, cand):
                continue
            # Owner-approval pre-execution gate (Hughes 2027-01-02):
            # restricted tasks are never claimed without approval.
            gate = owner_approval.check(
                _approval_conn(conn),
                f"{cand['title']} {cand['goal']}")
            if not gate["allowed"]:
                _event(conn, cand["id"], "approval_blocked",
                       json.dumps(gate, ensure_ascii=False))
                continue
            if cand["resource"] == "heavy" and execution != "actions" \
                    and heavy_running >= HEAVY_LOCAL_LIMIT:
                _event(conn, cand["id"], "throttled",
                       "heavy local limit reached; run on GitHub Actions")
                continue
            cur = conn.execute(
                "UPDATE tasks SET status='running', owner=?, "
                "lease_expires=?, updated_at=? WHERE id=? AND status='pending'",
                (owner, now + lease_seconds, now, cand["id"]))
            if cur.rowcount == 1:
                _event(conn, cand["id"], "claim", f"owner={owner}")
                return dict(conn.execute(
                    "SELECT * FROM tasks WHERE id=?", (cand["id"],)).fetchone())
        return None


def heartbeat(conn, task_id, owner, lease_seconds=DEFAULT_LEASE_SECONDS):
    cur = conn.execute(
        "UPDATE tasks SET lease_expires=?, updated_at=? WHERE id=? "
        "AND owner=? AND status='running'",
        (time.time() + lease_seconds, time.time(), task_id, owner))
    return cur.rowcount == 1


_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
_PLACEHOLDERS = {"", "evidence", "demo evidence", "todo", "tbd", "n/a", "ok"}


def complete(conn, task_id, owner, commit_sha, evidence):
    """Worker completion -> awaiting_review. Never self-closes.

    Evidence is validated: a real commit SHA (7-40 hex) and substantive
    evidence text are required; placeholders are rejected, task stays
    running so the worker can resubmit honestly.
    """
    ev = (evidence or "").strip()
    if not _SHA_RE.match((commit_sha or "").strip()) \
            or len(ev) < 8 or ev.lower() in _PLACEHOLDERS:
        _event(conn, task_id, "complete_rejected",
               "invalid commit SHA or placeholder evidence")
        return False
    cur = conn.execute(
        "UPDATE tasks SET status='awaiting_review', commit_sha=?, "
        "evidence=?, lease_expires=NULL, updated_at=? WHERE id=? "
        "AND owner=? AND status='running'",
        (commit_sha, evidence, time.time(), task_id, owner))
    if cur.rowcount == 1:
        _event(conn, task_id, "complete",
               f"commit={commit_sha} evidence={evidence}")
        # Delivery immediately prepares the next task (buffer), before
        # QG review, so pass can auto-claim without a search gap.
        row = conn.execute("SELECT route FROM tasks WHERE id=?",
                           (task_id,)).fetchone()
        if row:
            replenish(conn, row["route"])
    return cur.rowcount == 1


def review(conn, task_id, reviewer, passed, note, next_owner=None):
    """QG independent review, atomic under BEGIN IMMEDIATE.

    Pass closes + auto-claims the route's next task (default: back to the
    worker who just delivered, so pass always dispatches; explicit
    next_owner overrides). Fail returns the task as rework. Reviewer must
    differ from the worker owner. Guarded UPDATEs make a concurrent
    second review a no-op rejection, never a double close/dispatch.
    """
    conn.execute("BEGIN IMMEDIATE")
    try:
        row = conn.execute("SELECT * FROM tasks WHERE id=?",
                           (task_id,)).fetchone()
        if row is None or row["status"] != "awaiting_review":
            conn.execute("COMMIT")
            return {"ok": False, "reason": "not awaiting_review"}
        if reviewer == row["owner"]:
            _event(conn, task_id, "review_rejected_self", reviewer)
            conn.execute("COMMIT")
            return {"ok": False, "reason": "self-review forbidden"}
        now = time.time()
        if not passed:
            cur = conn.execute(
                "UPDATE tasks SET status='pending', owner=NULL, "
                "attempts=attempts+1, review=?, updated_at=? WHERE id=? "
                "AND status='awaiting_review'",
                (f"FAIL by {reviewer}: {note}", now, task_id))
            if cur.rowcount != 1:
                conn.execute("COMMIT")
                return {"ok": False, "reason": "not awaiting_review"}
            _event(conn, task_id, "review_fail", note)
            conn.execute("COMMIT")
            return {"ok": True, "closed": False, "rework": True}
        cur = conn.execute(
            "UPDATE tasks SET status='done', review=?, updated_at=? "
            "WHERE id=? AND status='awaiting_review'",
            (f"PASS by {reviewer}: {note}", now, task_id))
        if cur.rowcount != 1:
            conn.execute("COMMIT")
            return {"ok": False, "reason": "not awaiting_review"}
        _event(conn, task_id, "review_pass", note)
        nxt = _claim_locked(conn, row["route"],
                            next_owner or row["owner"],
                            DEFAULT_LEASE_SECONDS, now)
        if nxt:
            conn.execute("UPDATE tasks SET next_task=? WHERE id=?",
                         (nxt["id"], task_id))
        conn.execute("COMMIT")
        return {"ok": True, "closed": True, "next": nxt}
    except Exception:
        conn.execute("ROLLBACK")
        raise


def block(conn, task_id, owner, reason):
    cur = conn.execute(
        "UPDATE tasks SET status='blocked', evidence=?, lease_expires=NULL, "
        "updated_at=? WHERE id=? AND owner=? AND status='running'",
        (f"BLOCKED: {reason}", time.time(), task_id, owner))
    if cur.rowcount == 1:
        _event(conn, task_id, "blocked", reason)
    return cur.rowcount == 1


def _ready_pending(conn, route):
    rows = conn.execute(
        "SELECT * FROM tasks WHERE route=? AND pool='route' "
        "AND status='pending' ORDER BY priority, created_at",
        (route,)).fetchall()
    return [r for r in rows if _deps_done(conn, r)]


def buffer(conn, route):
    """Current / next / upcoming for one route (task buffer)."""
    replenish(conn, route)
    current = conn.execute(
        "SELECT * FROM tasks WHERE route=? AND status='running' "
        "ORDER BY updated_at LIMIT 1", (route,)).fetchone()
    ready = _ready_pending(conn, route)
    upcoming = conn.execute(
        "SELECT * FROM tasks WHERE route=? AND status='pending' "
        "AND id NOT IN (%s) ORDER BY pool DESC, priority, created_at"
        % (",".join("?" * len(ready)) or "''"),
        (route, *[r["id"] for r in ready])).fetchall() if True else []
    return {
        "current": dict(current) if current else None,
        "next": dict(ready[0]) if ready else None,
        "upcoming": [dict(r) for r in upcoming],
    }


def route_states(conn, execution="local"):
    """Exactly one of the five honest states per route. A route with
    no running task is never reported executing."""
    running_total = conn.execute(
        "SELECT COUNT(*) c FROM tasks WHERE status='running'"
    ).fetchone()["c"]
    heavy_running = conn.execute(
        "SELECT COUNT(*) c FROM tasks WHERE status='running' "
        "AND resource='heavy'").fetchone()["c"]
    out = {}
    for route in ROUTES:
        buf = buffer(conn, route)
        counts = {r["status"]: r["c"] for r in conn.execute(
            "SELECT status, COUNT(*) c FROM tasks WHERE route=? "
            "GROUP BY status", (route,)).fetchall()}
        nxt = buf["next"]
        if buf["current"]:
            state, reason = "executing", f"owner={buf['current']['owner']}"
        elif counts.get("awaiting_review"):
            state, reason = "awaiting_review", "delivered, QG review owed"
        elif nxt and (running_total >= MAX_CONCURRENT_ROUTES or
                      (execution != "actions" and nxt["resource"] == "heavy" and
                       heavy_running >= HEAVY_LOCAL_LIMIT)):
            state, reason = "resource_waiting", (
                f"{running_total}/{MAX_CONCURRENT_ROUTES} routes executing")
        elif nxt:
            state, reason = "ready_to_claim", "next task prepared"
        elif counts.get("blocked"):
            state, reason = "blocked", "blocked task, no ready next"
        else:
            state, reason = "blocked", "queue empty, no backlog task"
        out[route] = {"state": state, "reason": reason, "counts": counts,
                      "current": buf["current"]["id"] if buf["current"] else None,
                      "next": nxt["id"] if nxt else None,
                      "upcoming": [t["id"] for t in buf["upcoming"]]}
    return out


def dispatch_next(conn, owner, execution="local"):
    """Claim for the highest-priority route with a ready task
    (CI > SBOM > database > rest), respecting the concurrency cap.
    Returns (route, task) or (None, None) when full / nothing ready."""
    states = route_states(conn, execution=execution)
    for route in sorted(ROUTES, key=lambda r: ROUTE_PRIORITY[r]):
        if states[route]["state"] == "ready_to_claim":
            task = claim(conn, route, owner, execution=execution)
            if task:
                return route, task
    return None, None


def audit(conn, now=None, stale_seconds=3600):
    """QG patrol: flag delivery without replenishment / stale states.
    Findings are facts for the controller, never auto-closed."""
    now = time.time() if now is None else now
    findings = []
    states = route_states(conn)
    for route, info in states.items():
        if info["state"] == "ready_to_claim" and info["next"]:
            row = conn.execute("SELECT updated_at FROM tasks WHERE id=?",
                               (info["next"],)).fetchone()
            if row and now - row["updated_at"] > stale_seconds:
                findings.append({"route": route, "kind": "unclaimed_ready",
                                 "task": info["next"],
                                 "age_seconds": int(now - row["updated_at"])})
        if info["state"] == "blocked" and info["reason"].startswith("queue empty") \
                and info["counts"].get("done"):
            findings.append({"route": route, "kind": "starved_after_delivery",
                             "task": None, "age_seconds": None})
        for row in conn.execute(
                "SELECT id, updated_at FROM tasks WHERE route=? "
                "AND status='awaiting_review'", (route,)).fetchall():
            if now - row["updated_at"] > stale_seconds:
                findings.append({"route": route, "kind": "review_stale",
                                 "task": row["id"],
                                 "age_seconds": int(now - row["updated_at"])})
        for row in conn.execute(
                "SELECT id, lease_expires FROM tasks WHERE route=? "
                "AND status='running' AND lease_expires IS NOT NULL "
                "AND lease_expires < ?", (route, now)).fetchall():
            findings.append({"route": route, "kind": "lease_expired",
                             "task": row["id"], "age_seconds": None})
    return findings


def status(conn):
    rows = conn.execute(
        "SELECT route, status, COUNT(*) c FROM tasks GROUP BY route, status"
    ).fetchall()
    out = {r: {} for r in ROUTES}
    for row in rows:
        out.setdefault(row["route"], {})[row["status"]] = row["c"]
    return out


def activity(conn, limit=50):
    return [dict(r) for r in conn.execute(
        "SELECT seq, ts, task_id, kind, detail FROM events "
        "ORDER BY seq DESC LIMIT ?", (limit,)).fetchall()]


def demo(db_path=None):
    """One full automatic handover in an isolated temp DB.

    db_path is accepted for compatibility but never opened: demo must
    not claim/close real queue tasks.
    """
    with tempfile.TemporaryDirectory(prefix="jarvis-sched-demo-") as td:
        return _demo_run(str(Path(td) / "demo.db"))


def _demo_run(db_path):
    conn = connect(db_path)
    seed(conn)
    lines = []
    task = claim(conn, "reliability", "worker-A")
    lines.append(f"1. worker-A claimed {task['id']}: {task['title']}")
    dup = claim(conn, "reliability", "worker-B")
    lines.append(f"2. duplicate claim by worker-B got: "
                 f"{dup['id'] if dup else None} (different task, never same)")
    if dup:
        complete(conn, dup["id"], "worker-B", "de00001",
                 "demo evidence: isolated run")
        review(conn, dup["id"], "quality-guardian", True, "demo pass")
    complete(conn, task["id"], "worker-A", "de00123",
             "demo evidence: 12 passed")
    lines.append("3. worker-A completed -> awaiting_review (not self-closed)")
    self_rev = review(conn, task["id"], "worker-A", True, "self")
    lines.append(f"4. self-review rejected: {self_rev['reason']}")
    result = review(conn, task["id"], "quality-guardian", True,
                    "evidence verified")
    nxt = result["next"]
    lines.append(f"5. QG pass -> closed; auto-claimed next for worker-A: "
                 f"{nxt['id'] if nxt else None}: "
                 f"{nxt['title'] if nxt else '-'}")
    lines.append(f"6. route status: {json.dumps(status(conn)['reliability'])}")
    conn.close()
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=".jarvis-autonomous/tasks.db")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    p = sub.add_parser("claim"); p.add_argument("route"); p.add_argument("owner")
    p.add_argument("--execution", choices=("local", "actions"), default="local")
    p = sub.add_parser("complete")
    p.add_argument("task"); p.add_argument("owner")
    p.add_argument("commit"); p.add_argument("evidence")
    p = sub.add_parser("review")
    p.add_argument("task"); p.add_argument("reviewer")
    p.add_argument("verdict", choices=("pass", "fail")); p.add_argument("note")
    p.add_argument("--next-owner")
    sub.add_parser("tick")   # patrol: recover leases, replenish, report
    sub.add_parser("status")
    p = sub.add_parser("states")
    p.add_argument("--execution", choices=("local", "actions"), default="local")
    sub.add_parser("audit")
    p = sub.add_parser("buffer"); p.add_argument("route")
    p = sub.add_parser("dispatch-next"); p.add_argument("owner")
    p.add_argument("--execution", choices=("local", "actions"), default="local")
    sub.add_parser("demo")
    args = parser.parse_args(argv)
    if args.cmd == "demo":
        print("\n".join(demo()))
        return 0
    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    conn = connect(args.db)
    if args.cmd == "init":
        print(f"seeded {seed(conn)} tasks; status={json.dumps(status(conn))}")
    elif args.cmd == "claim":
        task = claim(conn, args.route, args.owner, execution=args.execution)
        print(json.dumps(task, ensure_ascii=False) if task else "NONE")
    elif args.cmd == "complete":
        print(complete(conn, args.task, args.owner, args.commit, args.evidence))
    elif args.cmd == "review":
        print(json.dumps(review(conn, args.task, args.reviewer,
                                args.verdict == "pass", args.note,
                                args.next_owner), ensure_ascii=False,
                         default=str))
    elif args.cmd == "tick":
        recovered = recover_expired(conn)
        promoted = {r: replenish(conn, r) for r in ROUTES}
        print(json.dumps({"recovered": recovered, "promoted": promoted,
                          "states": route_states(conn),
                          "audit": audit(conn)}, ensure_ascii=False))
    elif args.cmd == "status":
        print(json.dumps(status(conn), ensure_ascii=False))
    elif args.cmd == "states":
        print(json.dumps(route_states(conn, execution=args.execution), ensure_ascii=False))
    elif args.cmd == "audit":
        print(json.dumps(audit(conn), ensure_ascii=False))
    elif args.cmd == "buffer":
        print(json.dumps(buffer(conn, args.route), ensure_ascii=False,
                         default=str))
    elif args.cmd == "dispatch-next":
        route, task = dispatch_next(conn, args.owner, execution=args.execution)
        print(json.dumps({"route": route, "task": task},
                         ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
