# REDIS-CHECK-B 2026-12-28

Residual redis shapes after redis-check/cache-check-b/lease a-e.
Judgement stays in `src/common/cache_value.py` (shadow/split-secret
delegate org authority, encoded shadow delegates grant, DNS host
shape delegates admin egress authority, connect timeout delegates
ttl authority). No second copy.

## Defects (probe-proven, temp dir only)
1. Empty prefix: `RedisCacheTier(prefix="").clear()` deleted every
   tenant's keys; stats counted the whole keyspace. Boundaryless
   prefix (`app`) spanned `apple:`/`app2:`. Prefix is now a
   namespace: non-empty, unpadded, ending in a separator
   (`jarvis:cache:`/`p:`/`cache-`; glob chars stay literal).
2. Empty/padded/PUA/leading-mark/fullwidth/percent-encoded and
   split-secret (`s.k-<token>`) keys and prefixes were second
   identities beside the bare one, split secret evading the exact
   scan into the keyspace. Refused; cafe/Chinese/`100% sure`/
   `llama3:8b` keep.
3. Redis URL query/fragment rode to `from_url` (query
   password/socket_timeout overrides judged config), db path was
   any text (`/abc`/`/-1`/`/01`/`/0/extra`/`/999999`), and
   underscore/trailing-dot/hex/inet_aton/encoded/uppercase hosts
   were second server spellings. Canonical scheme/host/db only
   (db 0..1023); unix path rejects encoded/dot-segment/query.
4. Giant-int connect_timeout and cache timestamp crashed
   `float()` before range judgement; -0.0 timestamp non-canonical.
5. `redis_keys_or_empty` bytes rode into `delete()` unjudged
   (NUL/secret/non-UTF8); str/bytes spellings of one key counted
   and deleted twice. Bytes judge as text, first spelling wins.

## Verification
Guard `tests/test_redis_check_b_20261228.py` red 6 -> green 6.
Narrow regression redis/cache-b/cache/lease-e guards 21 passed
(`--noconftest`, local cachetools stub: package absent locally,
known baseline; terminal state is CI). Tests zero deleted.
Stock bad rows not rewritten/deleted. Unverified: CI terminal,
full conftest, resident old tree, Windows, real redis.
