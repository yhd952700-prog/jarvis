# Result check 2026-12-27

Scope: `orchestration.aggregate()` verdict refill / local result
read-back residual. Outcome aggregate-result contract, aggregate
evaluation contract, batch_result and output read-back already
judged, not redone; TS core untouched. Probe first.

True defects fixed, judgement sole authority
`src/common/result_value.py`:
1. Tampered verdict crashed refill (short/garbage items, garbage
   usage_total, string error, unhashable container
   status/overall/error-code) or rode verbatim (container status,
   `"false"`/negative counts, bool tokens). Only shapes the TS
   core emits refill (status/overall enums, counts sum to items,
   usage exact int or canonical BigInt decimal string); garbage
   error reads neutral runtime, known error code kept.
2. Local containers stringified into the result
   (`str({'api_key': ...})` output, container bot_id/bot_name/
   error/goal_id/description/synthesis/model). Refill fields
   judged bounded; garbage reads None, never repr.
3. Live `by_label` alias rode with secret fields. Cleaned bounded
   copy, secret keys dropped, judged buckets only.
4. Bare-string/None tasks crashed/char-split; task missing
   metadata crashed. Garbage tasks fail closed RuntimeError,
   missing attrs read as fact errors.

Guard red 6 -> green 7. Regression guard+outcome+aggregate+
dual aggregate-result 19 passed (`--noconftest`, high load
labelled; terminal by CI). One existing assertion updated:
by_label identity `is` encoded the live-alias defect, now
equality + not-is. Stock bad rows not rewritten/deleted.
Unverified: CI terminal, full conftest, resident old tree,
Windows, true model/account.
