# Episode check — 2026-12-26

Residual surface after memory-check b (episodic/meta main shapes not
redone). Sole authority remains `src/common/memory_value.py`
(new `judged_timestamp` / `judged_duration_ms`; sensitive-key
normalisation strips spaces/case/hyphens). Probe-proven defects fixed:

1. Direct `EpisodeEvent`/`EpisodeSequence`/`ReplayResult` construction
   stored containers, NaN duration, token data verbatim — now judged
   in `__post_init__` like `Episode`.
2. `Episode` direct: container id, garbage `end_time` crashed
   `duration_ms`, junk events rode in, `" token "` context key leaked.
   Now cleaned; duration never negative/crashing.
3. Event trim grew past cap for small caps (max=2 reached 14 events,
   `events[-0:]` kept all). Trim now budgets cap-1 before append;
   length never exceeds cap.
4. Re-finish left the episode in the old outcome index (counted as
   both success and failure) and duplicated lessons. Index moves,
   lessons dedup.
5. Eviction left stale tag/goal/outcome indexes; stats counted
   evicted episodes. Indexes cleaned, stats count live episodes.
6. Mutated rows (`events=["junk"]`, `start_time="bad"`) crashed
   replay/replay_batch. Read paths clean events/timestamps first.

Guards `tests/test_episode_value_guards.py` red 6 -> green 6;
episodic + memory guards regression 20 passed (`--noconftest`
high-load labelled, CI terminal proof). Ruff F,E9 clean.
Unverified: CI terminal, full conftest, resident old tree, live
model memory loop. Not pushed public, no tags.
