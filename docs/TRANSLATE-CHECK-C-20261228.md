# TRANSLATE-CHECK-C 2026-12-28

Residual shapes only; translate-sweep/check 20261226 and
language-check 20261228 judged surfaces not redone. Probe
temp-only first, all hit. Judgement stays sole authority
`src/common/translate_value.py`.

## True defects fixed
1. Evil str/int subclass hooks crashed text/translated/cache
   judgement. Plain copies / exact int now; hooks never run.
2. Junk cache default (10**9) unbounded the cache. Default
   itself bounded, else shipped default.
3. Supported-language shape: None crashed, bare string
   iterated per character, unbounded iterable scanned,
   evil codes rode. Exact containers, bounded 1000, plain
   copies.
4. zh script ignored: zh-Hant resolved Simplified. Script
   beats region (Hant->zh-TW, Hans->zh-CN); Argos zh-CN ->
   zh-TW no longer refused as same language, zh-CN -> zh
   still refused.
5. Provider reply bidi/format controls (U+202E) rode to
   display. Cc/Cf refuse; ZWNJ/ZWJ/newline/tab kept.

## Verification
Guard tests/test_translate_check_c_20261228.py red 5 ->
green 6. Narrow regression 35 passed (--noconftest
labelled, CI terminal). Ruff F,E9 clean. Tests zero
deletion. Stock bad rows not rewritten/deleted.
Unverified: CI terminal, full conftest, resident old
tree, Windows, real Argos pack/model.
