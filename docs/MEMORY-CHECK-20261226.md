# Host memory check — 2026-12-26

Read-only audit, slug memory-check, claim 1e9e922b56efcac3.
Baseline integration 480916587. No process killed, no quota probe,
no deletion, not pushed public. Hughes 2026-12-01 execution-risk
default consent (own verified code only).

## Measured (UTC, host recently restarted)
- 19:37:42Z: up 8 min, load 2.62/6.87/4.43. RAM 7.8Gi total,
  3.8Gi used, 202Mi free, 4.3Gi buff/cache, **4.0Gi available**;
  swap 1.0Gi total, 313Mi used, 710Mi free.
- /proc/meminfo same minute: MemTotal 8189768 kB,
  MemAvailable 4183548 kB, Cached 4192248 kB,
  Active(anon) 1798692 kB, Inactive(anon) 156056 kB,
  SwapTotal 1048572 kB, SwapFree 727984 kB, Shmem 261748 kB
  (19:37:47Z sample: MemAvailable 4406604 kB, available 4303Mi).
- 19:38:08Z: load 6.94/7.46/4.70, 3.3Gi used, 4.9Gi buff/cache,
  **4.5Gi available**, swap 306Mi used. Available memory is
  healthy; low "free" is page cache, not exhaustion.
- Pressure (/proc/pressure/memory): some avg10 5.71 -> 5.30,
  full avg10 0.01 -> 0.62. Memory pressure is mild; CPU pressure
  some avg10 ~84.6 is the binding contention (~1.5 shared CPU),
  matching the load-check register the same hour.
- vmstat 1s x3: si/so 0 (no active swap in/out during sample),
  swap used flat ~320Mi. /proc/vmstat oom_kill 1 since boot
  (host up 8 min; which process, unverified — no dmesg read).
- Top local RSS: hatch daemon ~651Mi (7.9%), python workers
  ~161Mi / ~140Mi / ~130Mi, rest <20Mi each. No single runaway
  local process; visible RSS sums well under "used", so part of
  host memory is outside this namespace — split unverified,
  not invented.
- cgroup memory.max/current not readable at /sys/fs/cgroup root
  in this namespace: per-cgroup ceiling unverified, no probe.

## Lines / claims at check
Claims total 592: done 546, completed 27, superseded 5, failed 6,
running 8 (incl. this line and ci-watch singleton).
Worktrees registered 60 at 19:37Z. Recount live before quoting.

## Ruling (unchanged standing discipline)
- Keep 6 genuine lines max; refill on completion, never idle
  until Jarvis delivery; heavy work staggered. Memory headroom
  (~4.0-4.5Gi available) does not raise the line cap — CPU is
  the ceiling, and heavy/full-suite work still waits for
  load < 4 sustained.
- Light --noconftest testing under overload is labelled as such;
  terminal proof remains CI. Large temporaries on main disk,
  never 700MB+ in /tmp; no quota probe.
- Unverified: cgroup ceiling, out-of-namespace memory split,
  oom_kill victim, CI terminal state.

## Agent memory residual check (memory-check b, 2026-12-26)
Host-memory register above unchanged. Residual surface: episodic +
meta memory (working memory already dual-engine judged, not redone).
New sole authority `src/common/memory_value.py`, flag judgement
delegated to upgrade_value. Probe-proven defects fixed: container
goal/claim crash, bare-string lessons/tags/sources char-split,
banana outcome/confidence stored, "false" recall/judgment counted
correct, NaN importance/confidence, garbage id/limit read crashes,
context token riding. Guards `tests/test_memory_value_guards.py`
red 6 -> green; enhanced-memory regression included.
Unverified: CI terminal, full conftest, resident old tree, live
model memory loop. Not pushed public, no tags.

## Curated/sleep/watchdog residual check (memory-check c, 2026-12-26)
Episodic/meta (b), account-memory sweep, import and vault surfaces
not redone. Residual: Hermes bounded curated memory, kernel sleep
judgement shapes, gateway memory watchdog thresholds. Judgement
stays in `src/common/memory_value.py` (extended: identity, char
limit, bytes, interval, text-or-none, surrogate rejection).
Probe-proven defects fixed: scan/parse container crash, bare-string
curated texts char-split, container items repr-riding into context
(token field), garbage limit crash/NaN unbounded, snapshot/key
garbage scope/owner repr, container content stored as repr, empty
old_text patch insertion, delimiter-bearing entry splitting on
read, container space_id / whitespace employee identity, garbage
char_limits crash/negative bound, preference bare-string tags
char-split (preference missed), pack_items bare/garbage/missing
crash and tag char-split, cyclic entry_text recursion, watchdog
garbage thresholds/interval/RSS/callbacks/marker (negative restart
threshold confirmed restart, string RSS crash, NaN RSS read ok).
Guards `tests/test_memory_check_c_20261226.py` red 6 -> green 6;
narrow regression 16 passed (`--noconftest`, high load labelled).
Sleep-consolidation full tests fail locally on missing `regex`
module in tools venv (pre-existing environment, CI terminal).
Unverified: CI terminal, full conftest, resident old tree, live
model memory loop. Not pushed public, no tags. Stock bad rows are
read-cleaned, not rewritten (deletion awaits Hughes approval).
