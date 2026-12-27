# Atomic check 2026-12-27

Scope: atomic-write residual shapes (`src/common/atomic_write.py`):
bytes/text/JSON writers, bounded state/principals/document loads,
ledger txn/save, orphan-temp cleanup, file lock, storage-failure
describe. Glob literal-name cleanup (glob-check), lock path/timeout
(lock-check), path/store/glob/quote (path-check) not redone.
Probes only in temp dirs, first proved:

1. `atomic_write_json` / `save_json_state` / `save_principals_store`
   / document mixin wrote `NaN`/`Infinity` (invalid JSON);
   `trailing_newline="false"` added the newline.
2. Evil str/dict/PathLike/exception hooks crashed echoing their
   text; container path/text/data/encoding/principal/factory/lock
   crashed raw; surrogate text echoed in the encode error.
3. Duplicate JSON keys silently overwrote rows in
   `load_json_state`, principals store and document mixin;
   `NaN` constants were accepted on load; reads were unbounded
   (64MiB generic / 16MiB state caps now).
4. Orphan cleanup deleted a user's own `store.json.backup.tmp`
   (any `name.*.tmp` matched); now only mkstemp-shaped
   `name.<8 random>.tmp`. Existing glob guard updated to the true
   mkstemp shape, assertions unchanged. Existing file mode is
   preserved across replace (0644/0755 no longer tightened to
   0600); new files stay 0600; symlink targets are replaced as
   links, never followed.
5. A symlinked lock path wrote the placeholder byte into its
   target; lock open is now `O_NOFOLLOW` (where available).

Fix: judgement sole authority `src/common/atomic_value.py`
(path/bytes/text/encoding, strict plain-JSON payload both ways,
principal/label/error-type/lock, exception text/errno without
running hooks, orphan-temp shape), delegating path text to
`path_value`. Garbage fails closed neutrally, nothing echoes.

Guard `tests/test_atomic_check_20261227.py` red 7 -> green 7.
Narrow regression atomic+glob+path+lock-b/c 37 passed;
backend-five10/19/24/25 + totp guards 83 passed / 2 red
(requests_toolbelt missing in venv; principals label/corrupt
message fixed in-batch, retest green) — all `--noconftest`
under load, CI terminal is authoritative. Ruff F,E9 clean.

Residual: stock bad rows are read-cleaned/skipped, not rewritten
or deleted (Hughes approved deletion; backup + list + CI-green
round required, no data deleted here). Unverified: CI terminal,
full conftest, resident old tree, Windows sharing-violation
retry / O_NOFOLLOW absence, true accounts.
