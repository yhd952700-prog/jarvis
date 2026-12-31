# Jitter check 2026-12-27

Residual jitter surface; backoff-check (scheduler/providers/
coordination attempt), resilience-check (RetryConfig jitter_factor)
and signal_envelope reconnect jitter already judged, not redone.
Probe first.

## Defects (authority extended: `src/common/backoff_value.py`)
1. Supervisor restart wait added `uniform(0, delay*0.25)` on top of
   the capped delay, so the wait reached 1.25x `backoff_max_s` --
   the configured maximum was not a maximum. Now
   `positive_jitter_delay(delay, 0.25, cap=backoff_max_s)`.
2. Coordination lock `_backoff_sleep` slept up to 1.5x
   `_RETRY_MAX_SLEEP`. Now capped after jitter.
3. `_JitterWait` took factor/delay raw: garbage crashed, NaN slept
   NaN, and jitter could push the wait above `max_delay` (the old
   docstring said so). Now `jittered_delay` judges both and clamps
   to [0, max_delay] after jitter; `Retry` passes its cap.
   Providers (cap after jitter) and signal_envelope (full jitter
   inside cap) were already correct and are unchanged.

## Verification
Guards red 4 then green 4 passed, 1 skipped (tenacity absent in the
local venv; CI terminal state governs). Regression backoff guards +
signal envelope: 12 passed, 1 pre-existing scheduler-enqueue red
(same on the clean tree, stash-proven), insecure-random guard reds
are sparse-tree missing ui2 files. ruff F,E9 clean. `--noconftest`
under load, labelled. Unverified: CI terminal, full conftest,
resident old tree, Windows real machine. Stock bad rows not
rewritten (deletion needs Hughes approval).
