# Mem0 / Letta memory-consolidation open-source audit 2026-12-26

Baseline integration/jarvis-2.0 17fa3b627. Hughes approved the HKUDS
verdict (nanobot borrow-design only, LightRAG trigger-gated) and the
follow-up: if memory consolidation is to be filled, audit Mem0/Letta
(more mature) instead of adopting nanobot whole. Hughes execution-risk
default consent applies to Jarvis own verified code only.

Method: shallow clones read as plain text only
(~/workspace/jarvis-upstream/mem0-letta/{mem0,letta,letta-code});
no upstream code was run, installed, imported, or copied into Jarvis
in this slice. Upstream heads at clone time: mem0 01e71093f862
(2026-12-16), letta 8816d3a85168 (2026-10-18, pointer repo),
letta-code 593eec299fb5 (2026-12-26). Star counts quoted to Hughes
earlier (~25k Mem0 / ~15-24k Letta) are search-result figures, not
re-measured here.

## Licences (verified in-tree LICENSE + package metadata)
- Mem0: Apache-2.0; package mem0ai 2.2.1, Python >=3.10. Core deps:
  qdrant-client, pydantic, openai, httpx, posthog, pytz, sqlalchemy,
  protobuf. Optional extras pull many vector stores / spacy etc.
- Letta: Apache-2.0 in both repos. letta-ai/letta is now a pointer:
  its README says current source lives in letta-ai/letta-code and the
  archive branch holds the retired V1 API server. letta-code package
  @letta-ai/letta-code 0.34.123, license Apache-2.0, Bun/Node harness.
- Both Apache-2.0 = licence-compatible with Jarvis MIT, provided
  licence/NOTICE obligations are kept for any copied portion
  (NOTICE/SBOM same round). No AGPL/SSPL/BSL surface in the root
  licences; transitive deps still need per-dep audit before any new
  direct-dependency adoption.

## Key finding: Mem0 is already in Jarvis, default off
This audit does not start from zero. Jarvis already declares
mem0ai>=2.0.20 (locked 2.2.1) and src/knowledge/memory.py wraps it:
- Mem0Backend is an optional external backend, registered in
  src/knowledge/authority.py as derived_replica (not authoritative);
  account_memory stays the user long-term-memory authority and
  kernels/memory stays the agent-runtime memory authority.
- Default off: MemoryManager use_mem0=False unless explicitly enabled;
  employee/goal paths pass use_mem0=False, so mem0 is not even
  imported on those paths (import chain mem0 -> openai/qdrant is
  seconds-scale and kept off roster/request paths).
- Telemetry hard-disabled before import: upstream mem0 defaults
  MEM0_TELEMETRY to True with a PostHog host; Jarvis writes it off
  before `from mem0 import Memory` and does not accept re-enabling.
- Fail-closed cloud: unconfigured Mem0Backend refuses to default to
  OpenAI cloud; explicit config required, errors raise instead of
  silently degrading.
- Space handling: space_id passed through metadata with post-filter
  fail-closed on retrieval (authority register).
Verdict: keep exactly this shape. Do not promote Mem0 to authority,
do not default it on, do not take its server/dashboard/cloud forms
(auth/API-key server and managed platform conflict with Jarvis
no-login-wall + localhost/approval gates; agent self-signup for a
cloud key is never to be wired).

## Mem0 consolidation design: borrow, trigger-gated enablement
Upstream 2026 algorithm (README): single-pass ADD-only extraction
(one LLM call, no UPDATE/DELETE, memories accumulate), agent-generated
facts first-class, entity linking, multi-signal retrieval (semantic +
BM25 + entity fused), temporal reasoning. Honest caveat in upstream
README itself: headline benchmarks (LoCoMo 92.5 etc.) reflect the
managed platform with proprietary optimizations not in the OSS SDK;
OSS users should expect directionally similar, not identical numbers.
- Jarvis consolidation today: kernels/memory sleep_consolidate is the
  sole write authority; judgement (near-duplicate clustering) is TS
  dual-engine memory-sleep; src/kernels/memory/sleep.py records the
  standing rule that whole Mem0/Graphiti-class systems are not
  imported as a second memory truth. Graphiti temporal graph already
  sits under kernels/memory for entity/relation validity windows.
- Borrow (design only, zero code this slice): ADD-only accumulation
  with temporal ranking instead of destructive UPDATE/DELETE during
  sleep consolidation; entity-link boost as a retrieval signal;
  agent-confirmed facts stored at equal weight. Check sleep/Graphiti
  equivalents before building any of these; do not duplicate.
- Trigger to enable the existing Mem0 backend beyond shadow pilot
  (all required): resident Jarvis on pinned green tree; Hughes has
  connected a model with spend caps (extraction is an LLM call per
  add); isolated shadow run on Jarvis own memory corpus measuring
  recall quality + extraction cost vs current sleep consolidation;
  Space post-filter negative tests green. Adoption stays
  derived_replica; if it ever replaced a Jarvis surface, old code is
  deleted same round, NOTICE/SBOM updated same round.

## Letta verdict: borrow-design, never whole harness
Letta Code is a whole stateful agent harness: CLI/TUI, App Server,
channels (Telegram/Slack/Discord/custom), subagents, skills, hooks,
permissions, crons, remote computers, secrets, cloud default
(Letta Cloud stores memory/identity/conversations; local is opt-out
at setup). Agents rewrite their own memory, skills, prompts and even
the harness (mods). Adopting it whole would create a second agent
authority colliding with Jarvis Bot/Space isolation, approval gates,
task ledger and no-login-wall. Reject whole harness, cloud, channels,
remote-computer and secrets surfaces; Jarvis already owns each.
- Borrow (design only): memory blocks as named, inspectable context
  units; sleeptime/dreaming periodic reflection with manual
  /dream//reflect equivalents (Jarvis memory_sleep already exists -
  compare cadence/UX, do not duplicate); MemFS git-versioned context
  with restore point (same design family as nanobot Dream); a
  palace-style memory inspection view if workbench memory UX is
  revisited (UI singleton queue, shape rules apply).
- Self-rewriting prompts/harness: reject for Jarvis. Hughes shape
  rules and approval gates require changes to be proposed and
  approved, not self-applied by an agent; skill learning only via
  Jarvis existing skill approval flow.
- No extract candidate now: the memory pieces are inseparable from
  the harness/context model, and Jarvis equivalents (kernels/memory,
  account_memory, memory_sleep, Graphiti) already cover the surface.
  Re-audit only if a standalone, harness-free memory component is
  published upstream under a compatible licence.

## This slice
- Zero new dependencies, zero upstream code copied, no UI, no
  fixed-name, no staging/releases, enterprise untouched. Mem0 stays
  the already-declared optional backend, default off.
- Guard test tests/test_mem0_letta_audit_guard.py pins: this register
  present with both verdicts + triggers; no letta dependency appears
  in pyproject/requirements/uv.lock; Mem0 default-off and telemetry
  hard-disable invariants remain in src/knowledge/memory.py
  (adoption/enablement must update this register first).
- Not verified: upstream runtime behaviour, Mem0 OSS recall/cost on
  Jarvis corpus, Letta local-backend behaviour, transitive dep
  licences beyond root, Windows. All require the trigger POCs above.
