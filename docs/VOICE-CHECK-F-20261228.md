# VOICE-CHECK-F 2026-12-28

Scope: voice residual shadow identity / single-line label
shapes. voice a/b/c/d/e, speech a/b/c, clock-c voice clock
not redone. Probe temp-only first, all defects reproduced.
Judgement stays sole authority `src/common/voice_shape_value.py`,
labels delegate `usage_value.usage_label_or_none`.

## Defects fixed
1. Principal second identity: fullwidth alice enrolled apart
   from alice; Cyrillic homoglyph and reserved placeholders
   (null/none/global_legacy/role:admin) rode; inner
   newline/tab rode. Now canonical one identity, reserved
   refused, café/Chinese kept.
2. Header/label injection: single-line labels allowed inner
   newline/tab (`zh\nX-Evil: 1` header value). Now canonical
   single-line; multiline transcript bounded text keeps road.
3. Shadow duplicate keys: providers/status/evaluations
   fullwidth duplicates coexisted, padded spellings overwrote
   by order. Now conflict-drop. Voice names dedupe canonical.
4. Voice name fullwidth second voice, newline/homoglyph rode;
   speech text bidi/control rode to engines; wake fullwidth
   never matched; recording filename newline rode.
5. -0.0 second zero (similarities/cost/budget/status/
   evaluations) normalised; astronomical cost 1e308 capped
   at voice_value spend ceiling.

## Verification
Guard `tests/test_voice_check_f_20261228.py` red 5 -> green 5.
Narrow regression voice a-e + speech a-c + f: 64 passed
(--noconftest high-load label, CI terminal authoritative).
Ruff F,E9 clean. Tests zero deletions.

Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real mic/engine/account.
