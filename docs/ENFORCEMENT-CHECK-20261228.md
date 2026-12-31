# Enforcement-check 20261228

Scope: C-2 arming verdict (`src/security/c2_arming.py`) + kernel
enforcement control point (`src/kernels/_enforcement.py`) residual
shapes. Kernel first batch / 20261227 judged surfaces not redone.
Judgement sole authority `src/common/kernel_value.py`; no second copy.
24-house mockery stays open until they mock us as 变态真狠; this batch
repays "garbage rows read armed healthy".

## True defects (probe first, temp dir only)
1. Verdict fabrication: `enforced_actions=[""]`/`["x"]`/`[123]`/
   `[None]`/secret-shaped/bidi/10000 duplicates all read ARMED
   healthy. Now exact list/tuple, dotted action-name shape, deduped,
   capped 256; garbage reads unarmed.
2. Evil containers crashed the pure verdict (iterable `__iter__`,
   str-subclass `__str__`, mapping `get`). Now judged exact types,
   unreadable snapshot reads INVALID_SPEC, never raises.
3. Snapshot echo: giant (100k) config_error and secret-shaped
   env_var rode whole into error/note. Now bounded safe echo with
   generic fallback; env_var identifier-shape or constant.
4. Garbage posture `production=0` read healthy-unarmed; now only
   exact bool confirms posture, garbage fails loud. Authority mode
   judged folded (`ＦＵＬＬ` -> `full`, display axis only).
5. Spec folding inconsistency: fullwidth tier/action tokens failed
   loud while tier judgement folds; `is_enforced` lower/fullwidth/
   padded tier silently disarmed. Now NFKC-folded tokens (invisible
   filler stays fail-loud), action case folds to the known name,
   exempt action stays fail-loud, tier judged via
   `risk_tier_or_none` (now NFKC-aware).
6. `describe()` echoed raw env spec (secret-shaped included). Now
   known-shape echo only (`CRITICAL`, dotted actions), else
   `<invalid>`; config_error bounded safe echo.

## Verification
Guard `tests/test_enforcement_check_20261228.py` red 4 -> green 4.
Narrow regression guard+kernel 20261226/27+c2 arming+enforcement
c2/policy+risk classification 96 passed (`--noconftest`, high-load
labelled, terminal state per CI). Tests zero deleted.

## Residual / deployment notes
Stock bad rows not rewritten/deleted (Hughes approved deletion needs
backup+list+CI-green round; this line deleted no data). Deploy:
garbage enforced-action rows no longer count as armed; fullwidth
spec spellings now arm as intended; raw spec text no longer echoes.
Unverified: CI terminal, full conftest, resident old tree, Windows
real machine, real accounts.
