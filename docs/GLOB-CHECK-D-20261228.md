# GLOB-CHECK-D 2026-12-28

Residual glob shapes (first batch literal/KeyRing, b exact/secret/
unbounded, c fullwidth/NBSP/homoglyph/split-secret already judged,
not redone). Probe first, temp dir only, all proved.

## True defects fixed

1. `protected_path_match` (`src/common/path_glob.py`, sole
   authority): negation (`!data/**`), extglob (`+(data)/**` etc.)
   and malformed class (`data/[a-`, `data/[]`, `data/[z-a]`)
   patterns silently matched nothing and read unprotected.
   Garbage patterns now read protected, like
   `glob_pattern_or_none` refusals. Valid `[!x]`/ranges keep
   working; braces stay literal per contract.
2. `protected_basename_hit` (`src/common/validation_value.py`,
   sole authority): character-class wildcard basenames
   (`[m]aster.key`) bypassed judgement (only `*`/`?` counted);
   fullwidth/NFD shadow spellings read clean; homoglyph/invisible
   shapes read clean; evil str/list hooks crashed; bare-string /
   None / non-str / unbounded (>1024) protected containers read
   clean or crashed. Exact bounded shapes only, NFKC+Zs+casefold
   one identity, shadow/garbage reads hit. Host-command caller
   wildcard gate now also sees `[`.
3. `dangerous_flag`/`program_basename`: evil subclass hooks
   crashed; exact str only, garbage flag reads dangerous.
4. `expand_brace_word` / `redis_glob_literal`: evil str subclass
   rode through; exact text only.

## Verification

Guard `tests/test_glob_check_d_20261228.py` red 5 -> green 5.
Narrow regression glob a/b/c + bracex equivalence + d:
60 passed (`--noconftest`, high load labelled; terminal state
by CI). Ruff F,E9 clean. Tests zero deletion.

Residual: stock bad rows read-side refusal only, not rewritten
or deleted (Hughes-approved deletion needs backup + list + CI
green round). Unverified: CI terminal, full conftest, resident
old tree, Windows real machine, real shell glob expansion.
