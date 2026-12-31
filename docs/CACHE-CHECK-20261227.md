# CACHE-CHECK 20261227

Residual cache surfaces after cache-sweep/cache-sweep2 (invalidation,
bounded adapter caches), ttl-check (TTL shapes) and clock-check
(BoundedTtlDict stamps). Shape judgement lives in
`src/common/cache_value.py`, delegating caps to `limit_value` and
entry TTL to `ttl_value`; no second cache judgement. Garbage reads
as absent on read paths, raises without echoing on write paths, and
never rides into errors or stats.

## True defects fixed

1. LRU cache: `max_size` bool/float/huge was accepted, string
   crashed; unhashable/container keys crashed get/put and `None`
   was a live key; `get_stats()` returned the live stats object so
   callers could poison counters. Now the cap is a judged bounded
   int (zero keeps its shipped put-rejects meaning), keys are text,
   garbage reads miss, stats return a copy.
2. Batch cache: bare-string keys iterated characters (`"ab"` read
   keys `a`/`b`), list items crashed. Now keys must be a real
   sequence of text and items a mapping with text keys.
3. Entry/stats models: `CacheEntry.from_dict` garbage (container
   key, string hit_count/tags/timestamps) rode through and `touch`
   crashed; `CacheStats` garbage counts crashed rates or went
   negative. Now construction judges every field, mutated garbage
   reads 0 in rates/`to_dict`, tags copy out.
4. Disk tier: container key/directory crashed, bad-UTF8 and
   directory-as-file crashed get/cleanup, cleanup counted removals
   that never happened, value errors echoed the key. Now corrupt
   files are misses, cleanup counts only real unlinks, errors are
   neutral.
5. Redis tier: corrupt payload crashed get (and counted a hit
   first), `"false"` exists/delete read True, `clear()` deleted per
   character of a string key list, container prefix crashed. Now
   corrupt is a miss, only True/positive counts read True, key
   lists must be real sequences.
6. Multi-tier/BoundedTtlDict: unknown tier echoed the garbage value
   (sensitive fields included); unhashable keys crashed bounded
   reads and `pop` accepted extra defaults. Now errors are neutral,
   unhashable reads absent, `pop` matches dict arity.

## Guards

`tests/test_cache_check_guards.py` red 6 -> green 6
(`--noconftest` high load, CI terminal).

Residual: stored bad rows not rewritten (delete needs Hughes);
entry objects from the `cache` observation snapshot stay shared
(existing tests simulate expiry through them). Unverified: CI
terminal, full conftest, resident old tree, real redis/account
(Hughes connects after installing), Windows real machine.
