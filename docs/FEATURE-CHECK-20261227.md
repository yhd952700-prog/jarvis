# FEATURE-CHECK 20261227

Scope: feature-flag residual exact/secret/unbounded shapes
(`src/common/feature_flags.py` adapter + registry storage).
Mlops-check / mlops-check-b (feature store type validation,
duplicate register/view, offline exact/bounded/evict, offline
read valid/unexpired/judged, lineage) and experiment-check-b
judged surfaces not redone. Probe temp-only first, all hit.
Verdicts still belong to the TS core
(`sidecar/src/feature-flags-judgement.ts`); Python-side shape
judgement now belongs to the sole authority
`src/common/feature_value.py`.

## True defects fixed

1. **Bare-string sets widened to characters**: `allowlist="alice"`
   stored `{'a','l','i','c','e'}` so subject "a" was allowlisted
   and "alice" was not; `spaces="s1"` put Space "s" in scope.
   Define now accepts exact set/frozenset/list/tuple only, entries
   judged identities; bare string/dict/generator/evil iterable
   raises.
2. **Evil subclass impersonation**: evil str `__eq__`/`__hash__`
   matched allowlist subject, Space scope, and flag key; evil int
   percentage was accepted and stored. Identities and percentage
   facts are exact-type now; evil reads missing/undefined/refused.
3. **Secret/bidi/huge riding**: secret-shaped, bidi, newline, and
   100k-char keys defined and evaluated; secret allowlist entries
   stored and matched a secret subject. Judged identity (exact,
   stripped canonical, <=500, secret/bidi/control/surrogate-free)
   gates key/Space/subject/entries.
4. **Approval flag forgery/riding**: `approval_required="false"`
   read True; tampered stored approval (secret string, container)
   rode out raw in the verdict. Define requires exact bool; read
   returns exact bool or False.
5. **Container/garbage context**: list key/subject crashed
   unhashable, list Space read as present context and allowlist
   enabled, blank/secret/surrogate/huge subject read present or
   crashed bucket hashing. Garbage reads undefined/missing_context
   through the TS core, never crashes, never presents.
6. **Tampered stored rows**: bare-string allowlist substring-matched
   ("lic" in "alice"), bare-string spaces substring-scoped, dict /
   evil-property flag objects crashed and echoed. Stored rows read
   judged: exact `_Flag` only, exact containers scanned capped,
   garbage Space scope matches no Space (never widens to
   unrestricted), evil entries drop.
7. **Unbounded storage / garbage verdict**: 200k-entry allowlist
   stored whole; TS verdict action/enabled/reason were trusted
   raw. Sets cap at 10000 entries; verdict action/enabled/reason
   are exact-checked against the known sets, garbage fails closed.

## Verification

- Guard `tests/test_feature_check_20261227.py`: red 3, green 4.
- Narrow regression guard + dual-engine feature flags + tech20
  candidates: 22 passed (`--noconftest`, high load labelled;
  terminal state by CI). Gateway flag test with full conftest
  OOM-killed under load, not retried same way, unverified here.
- Ruff F,E9 clean on touched files; premerge as recorded in
  journal; tests zero deletions.

Residual: stored bad rows are read-judged/skipped, not rewritten
or deleted (Hughes deletion batch needs backup + list + CI-green
round; this line deleted no data). Redefine still overwrites by
design (caller replay after persistence; gateway define is
Space-owner gated). Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, real accounts.
