# caveman audit 2026-12-29

Object: JuliusBrussee/caveman (~12.4-12.9万星 queue snapshot), HEAD 95227c7.
Licence verified verbatim: root LICENSE Apache-2.0, NOTICE Copyright 2026
Julius Brussee, LICENSING.md: everything in repo Apache-2.0 from 3.0.0
(pre-3.0 split MIT/BSL kept in LICENSE-MIT; Caveman Cloud hosted service
separate commercial, not in repo, not learned). Direct code use permitted
with notice; this batch learned design only, no code copied. Static audit,
temp clone cleaned, never installed/run, no account touched.

## Three piles
- Already stronger: approval gates, Space isolation, memory provenance,
  secret/PII shape judgement, no default model, spend caps. Caveman
  rewrites agent traffic via local proxy/skill with no approval authority.
- Missing, worth learning (landed): compression fidelity judgement.
  Caveman core rule: shrink what agent reads/says, code/commands/paths/
  numbers/negations stay exact, original retrievable, user prompt never
  touched. Jarvis had compression mechanics, no fidelity authority: a
  summary dropping "not" or changing 42.5 to 43 could ride as faithful.
  Landed sole authority context_value.judged_compression /
  compression_may_use: exact bounded text, strictly shorter, original
  retrievable exact True, every protected token (code span, path,
  number, negation EN/ZH) survives verbatim with count; garbage None.
- Not learned: proxy rewriting all agent traffic by default, subscription
  login harvesting ("finds your logins"), hosted cloud, benchmark
  percentages as reliability, voice style forced on Hughes-facing text.
- Registered triggers: tool-output fold annotation with original fetch,
  cache-math fold timing, per-rock switches in settings, Blocks script
  reuse registry.

## Mockery repayment (no forbidden zone)
1. "why many token when few do trick" - Jarvis journal 4019份, context
   stuffed; fidelity judgement landed, token diet still owed.
2. Code stay exact - previously no authority; landed this batch.
3. Original retrievable - exact-True gate landed; true store wiring owed.
4. 12万星三端能跑 vs CI red / real backend not connected / Windows
   unverified / no formal package - still owed, honestly.

## Verification
Guard tests/test_caveman_audit_20261229.py red ImportError -> green 4.
Narrow regression caveman+context a/b/c: 21 passed / 1 red
(test_context_check_c authority_exact_secret_bounded, profile-value
baseline unrelated to this append-only diff), --noconftest labelled,
terminal state by CI. Ruff F,E9 clean. Unverified: CI terminal, full
conftest, Windows real machine, caveman runtime, Hughes visual check.
