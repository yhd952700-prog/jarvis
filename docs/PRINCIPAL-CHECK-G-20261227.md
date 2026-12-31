# Principal check g (2026-12-27)

Residual exact/secret/unbounded shapes; principal first batch/b/c/d/e/f,
human/participant judged surfaces not redone. Probe first in a temp
directory only; every item below reproduced before the fix. Judgement
stays with the sole authority `src/common/principal_names.py`
(secret shape delegates to `session_value.secret_shaped_text`).

## True defects fixed

1. **Secret-shaped principal accepted**: a credential-shaped name
   passed `principal_or_none` and rode every identity surface.
   Now refused.
2. **Invisible Mn suffix split**: CGJ (U+034F) and variation
   selectors (U+FE00–FE0F, U+E0100–E01EF) made one visual name
   into shadow principals. Now refused.
3. **Reserved spellings accepted**: `__unassigned__` and the
   Casbin `principal:` subject prefix passed the write judgement.
   Now refused.
4. **Catalog second authority**: `catalog_value.principals_or_empty`
   kept `human:alice` split from `alice` (owner could not see own
   models under the human spelling), accepted `role:` /
   secret-shaped / 150-char principals, scanned sets unbounded,
   and evil set/str subclass hooks crashed with the secret in the
   error. Now delegates to the principal authority.
5. **Audit scope split**: `stats_principals` kept `human:` spellings
   and `role:` reserved names. Now principal authority first,
   token shape second.
6. **Unbounded shapes**: a generator visibility set was
   materialised whole before the 1000 cap; megabyte whitespace /
   repeated `human:` prefixes were strip/slice scanned whole in
   `normalize_principal`. Now bounded pull (`islice`, unbound set
   iteration) and raw length judged first (4096).

Stock bad rows are read-surface refused/cleaned only, never
rewritten or deleted here (Hughes approved deletion; needs backup
+ list + CI-green round).

## Verification

- Guard `tests/test_principal_check_g_20261227.py`: red 5, green 5.
- Narrow regression guard + principal first/b/c/d/e/f + human-c +
  participant-b + audit-d: 47 passed / 2 red, both red on the
  clean baseline too (sparse-tree environment), `--noconftest`
  under load; CI is the terminal state.
- Ruff F,E9 clean; tests zero deleted.

Unverified: CI terminal state, full conftest suite, resident old
tree, Windows real machine, real accounts.
