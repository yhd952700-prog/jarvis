# CACHE-CHECK-B 2026-12-27

Residual exact/secret/bounded cache shapes after cache-check
(20261227). Probes in temp dirs first, all hit. Judgement stays in
sole authority `src/common/cache_value.py` (secret shape delegated
to `redaction.contains_secret` with a cheap prefix/length
prefilter so the hot path stays fast; strict JSON delegated to
`atomic_value.strict_json_loads`).

## True defects fixed

1. **Evil subclass key impersonation**: `str` subclass with
   `__eq__`/`__hash__` read another entry's value in LRU and
   BoundedTtlDict; evil list/dict fabricated tags/batch keys/update
   rows. Now exact types everywhere (BoundedTtlDict: exact
   text/int/tuple-of-scalars keys, exact-dict update capped).
2. **Secret-shaped / bidi / surrogate / unbounded keys** rode into
   LRU order, disk entry `key` field and redis keys; surrogate key
   crashed disk hashing. Keys/tags/prefix now bounded, Cc/Cf/Cs
   and secret shapes rejected.
3. **Disk tier**: duplicate-key JSON swapped expiry (last-wins),
   stored-key mismatch poison row served for another key, NaN
   expiry, symlinked entry file followed, predictable tmp path
   symlink overwrote a victim file, unbounded file read/blob.
   Now strict bounded JSON (16MiB), `O_NOFOLLOW` regular-file
   read, stored key must match, `mkstemp` O_EXCL temp, blob cap,
   `allow_nan=False`, symlink cache dir rejected, scan capped.
4. **Redis tier**: secret prefix rode into every key, duplicate-key
   / NaN payloads accepted, unbounded payload, garbage
   url/timeout, `_redact_url` kept query secrets. Now judged
   prefix/url/timeout, strict bounded payload, redaction strips
   query/fragment, clear only deletes prefixed keys.
5. **Tier impersonation / garbage construction**: evil-eq tier
   wrote memory when asked disk; `cache_tiers_available(123)`
   crashed and echoed exception text. Tier exact, construction
   judged, probe via mkstemp, reason is type name only.
6. **Counts/timestamps/tags/batch unbounded or evil**: evil
   int/float, 1e308 expiry (never expires), 100k tags/batch keys.
   Exact types, timestamp capped at 2100, tags ≤1000, batch
   ≤10000, entry `to_dict`/`from_dict` judged, tampered expiry
   reads expired, unset expiry short-circuits the sidecar
   round-trip on every hit.

## Verification

Guard `tests/test_cache_check_b_20261227.py` red 4 → green 4.
Narrow regression (extracted to temp dir, `--noconftest`, high
load labelled, cachetools stubbed in temp dir because the local
venv lacks it — CI uses the real package): multitier + lru
equivalence + cache-check guards + cache-sweep 1/2 = 83 passed,
8 failed / 1 error: 2 timing (epoch_expired sidecar IPC per hit,
pre-existing, partly mitigated by the unset-expiry short
circuit), 2 redis (redis-py absent in local venv), 2 fallback
(tenacity absent), 1 relay-secret (gateway surface changed by
another batch, untouched here), 1 registered-doc (sparse tree),
1 error missing conftest fixture. Final state per CI.

Stock bad rows: read-side judged/miss only, never rewritten or
deleted (Hughes approved deletion; needs backup + list + CI-green
round). Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real redis account.
