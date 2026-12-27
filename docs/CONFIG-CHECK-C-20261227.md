# CONFIG-CHECK-C 20261227

Scope: advanced-config write/read shapes + config-manager env
priority/stock shapes. Model-config (config-check-b) and
routine-config faces not redone. Probe first, defects evidenced.

Judgement sole authority: `src/common/config_value.py`
(text/entries/stored-entries/key, delegating policy_value).

Defects fixed:
1. Advanced write face: container list items/position str()-repr
   (secret) into saved config; mixed-type unknown group keys
   crashed sorted() and echoed keys. Now judged, neutral errors.
2. Collaboration read face: bare-string peer list substring-matched,
   garbage mode failed open, non-dict config crashed. Now
   fail-closed, bare string is one entry.
3. Memory sharing: stored "false"/1/[True] read as shared
   (company knowledge visible). Only real True shares now;
   derive_memory_scope same judgement.
4. App/skill read face: bare-string disabled lists substring
   matched; non-dict config crashed; empty/container ids.
   Now one-entry judgement, empty id denied.
5. budget_status: container spent/tokens/unpriced crashed
   int()/float(). Invalid spent reads unknown, tokens absent,
   unpriced zero; never blocks (unchanged).
6. Config manager: env vars (AI_PROVIDER_TYPE) were shadowed by
   lowercase defaults (looked effective, was not); YAML int keys
   crashed aliasing; JSON non-dict top level accepted; load errors
   echoed raw exception; get/contains unhashable crashed; get_all
   shallow copy aliased nested config; required-value container
   passed validation. All judged now.

Guards: tests/test_config_check_c_20261227.py red 6 -> green 6
(--noconftest, high load; ratio core stubbed in guard, sparse
tree). Regression config-check-b collection blocked by sparse
missing src.security (existing sparse env, labelled). Ruff F,E9
clean. Stock bad rows read-cleaned only, not rewritten/deleted
(Hughes approved deletion: backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real provider/account.
