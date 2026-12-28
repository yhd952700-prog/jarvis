# STORAGE-CHECK-B 2026-12-28

Residual storage shapes after storage-check (2026-12-27). Probes
(temp dir only) before fix, all confirmed; judgement stays in the
sole authority `src/common/storage_value.py`, delegating shadow /
split-secret / leading-mark / colon / encoded judgement to the
grant authority, invisible glyphs to approval, secret shape to
redaction. 24-house mockery stays on until it flips to awe at how
hard Jarvis is checked; this batch repays: a storage key respelled
was a second entry, and a secret-shaped key landed on disk.

## Defects fixed
1. Key second identities: evil str hooks, empty, `agent:alice` /
   `human/alice` namespace, `alice:ads` / `alice::$DATA`,
   percent-encoded, PUA, secret / split-secret, leading mark,
   edge/double colon, control, unbounded -- all refused.
   Composite `user:alice:api`, `llama3:8b`, `/api/v1`, cafe/CJK keep.
2. Tags: case-shadow duplicates keep first only; secret /
   split-secret / shadow keys and values dropped; evil dict reads
   empty; bounded 256.
3. Timestamp/count: giant int crashed `float()`, far-future read
   fresh forever, -0.0 non-canonical, evil int hooks crashed --
   exact types, 7-day skew cap, canonical zero.
4. JSON value: NaN/Infinity (not JSON) rode to disk, deep/huge/
   evil-hook values, secret-shaped strings anywhere inside --
   exact-type bounded walk (depth 64, nodes/text capped), finite
   numbers, no secret shape in the plaintext store.
5. Identity: namespace/Windows/encoded/ADS/shadow/secret second
   spellings refused; padding canonicalised; model slash/colon
   and spaced provider names keep.
6. Load: duplicate JSON keys refuse the envelope (last-wins
   silently replaced an entry), 64MiB bounded read, one bad
   (NaN/secret) row skipped without emptying the store, warning
   never echoes content, hash-chain shape bounded.

## Verification
Guard `tests/test_storage_check_b_20261228.py` red 6 -> green 6.
Narrow regression: guard only in sparse tree (`--noconftest`,
high load; terminal state is CI). Ruff F,E9 clean. Premerge script
absent from sparse tree, not run, stated honestly. No tests deleted.

## Residual / deployment
Stock bad rows are skipped on read, not rewritten or deleted
(Hughes approved deletion; needs backup + list + CI-green round).
Namespace/ADS/encoded/secret keys and secret-bearing values are
refused from now on. Unverified: CI terminal state, full
conftest, resident old tree, Windows real machine, real accounts.
