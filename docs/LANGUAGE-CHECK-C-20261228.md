# LANGUAGE-CHECK-C 2026-12-28

Residual language shapes; language a/b, locale a/b, sweeps
judged surfaces not redone. Probe temp-only first.
Judgement stays sole authority `src/common/locale_value.py`
(translate meaning in `translate_value`, delegating here).
24-house mockery stays on until it flips to awe.

## True defects fixed
1. Reserved/private primaries presented as a language:
   `und`/`zxx`/`mul`/`mis`/`non` and private-use `qaa`-`qtz`
   passed `language_tag_or_none` into Box/Stripe/translate
   target/source/STT/voice/vision while OCR already
   reserved the same set. Now refused in the one tag
   authority; `yue`/`cmn`/`tlh`/`zh-Hans-CN`/`de-CH-1901`/
   `es-419` kept.
2. STT garbage default verbatim: giant/secret-shaped
   `default` rode to the engine when the value was junk.
   Now the default is judged by the same authority,
   else `zh`; `en-US` default reads `en`.
3. Vision garbage default verbatim: same disease via a
   local `or default`. Now delegates new
   `language_tag_or_default` (judged value, else judged
   default, else `zh`).
4. Regional UI language read garbage: stored `en-US`/
   `zh-Hans-CN` fell back to Chinese. Now a well-formed
   tag whose primary is a shipped UI language denotes it;
   other languages/junk still refuse.
5. Plugin translate gateway raw input: junk/fullwidth/
   `auto` target and shadow spellings rode into the plugin
   while only its result was judged. Now target/source
   judged and normalized before the plugin, junk reads
   neutral 400, source `None` stays auto-detect.

## Verification
Guard `tests/test_language_check_c_20261228.py` red 5 ->
green 5. Narrow regression language/locale guards
24 passed (`--noconftest`, high load labelled; language-b
guard collection needs `requests_toolbelt` absent in the
tools venv, known baseline, excluded; terminal state is
CI). Ruff F,E9 clean (caught two mis-placed insertions
from a repeated anchor, removed before commit). Premerge
script not in sparse tree, not run honestly. Tests zero
deleted.

Stock bad rows not rewritten/deleted (Hughes approved
deletion needs backup + list + CI-green round; no data
deleted here). Deployment: reserved/private language
tags now refuse/read default; regional UI tags denote
their primary; plugin translate junk language reads 400.
Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real accounts/engines.
