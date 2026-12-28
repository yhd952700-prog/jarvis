# RETURNURL-CHECK 2026-12-27

Scope: return/next/redirect residual surface. oauth a/b/c, pkce,
redirect-sweep/check-b (credential strip), origin/cors first batches,
pagination/link-header already judged, not redone. Probe first in a
temp directory, all defects reproduced before fixing. Judgement stays
in the sole authority `src/common/url_parse.py` (yarl), with exact-type
entry in `origin_value` / `cors_value`.

## True defects fixed

1. Evil str subclass identity forge: `len()` hook bypassed the
   16384 URL cap; `strip()` hook in origin/cors entry returned a
   different origin (`canonical_origin_or_empty` yielded the forged
   host). Now exact `str` only in `parse_absolute_url`,
   `parse_origin_or_none`, `same_origin_as_host`, `cors_origin_or_none`.
2. `allowed_schemes` garbage: bare str iterated into characters,
   `None` entry crashed with `AttributeError`, evil entry hooked
   `lower()`, unbounded iterable walked whole. Now exact list/tuple,
   cap 32, entries exact scheme-shaped str, else `UrlParseError`.
3. Giant port digits (5000+) leaked bare `ValueError` from `int()`
   past callers catching only `UrlParseError`. Port text capped at
   10 digits before conversion; `:0443` still judged 443.
4. Double trailing-dot host (`example.com../`) canonicalized in
   `host`/`origin` but not in `normalized` — identity split between
   allowlist checks and downstream fetch. Refused; single trailing
   dot (legit FQDN) kept.
5. Surrogate text silently dropped by yarl in `normalized`; bidi
   controls percent-encoded into `normalized` while `raw` kept the
   spoofing text. Both refused; ordinary unicode paths still parse.

## Verification

- Guard `tests/test_returnurl_check_20261227.py` red 5 -> green 5.
- Narrow regression guard + cors/origin/redirect-b/url-sweep/yarl
  equivalence/oauth-c/pkce-b: 83 passed / 4 failed, all four sparse
  -tree environment (missing modules/files; 3 baseline-identical via
  stash, 1 missing `error_types` in sparse tree). `--noconftest`
  under host load, CI is terminal proof.
- ruff F,E9 clean; tests zero deletion.

Residual: stock bad rows read-side judged only, not rewritten/deleted
(Hughes approved deletion; needs backup + list + CI-green round).
Unverified: CI terminal, full conftest, resident old tree, real
accounts/upstreams, Windows real machine.
