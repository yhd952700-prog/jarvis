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

## 续批 b (same day)

Residual probes (temp dirs only) proved: principals store read a
directory / dangling symlink as an empty store (silent
unregister), `save_principals_store` wrote garbage rows + secret
extra keys that bricked the next load, `strict_json_loads`
accepted `1e999` as inf (state resave then bricked), JSON indent
garbage rode into the file and huge indent blew up, evil
exception `args`/`errno` property hooks crashed echoing secret,
a fake `threading.RLock` spoof passed lock judgement, the
document mixin empty-factory equality hook ran and a dangling
symlink read as an empty document, bounded reads hung forever
opening a fifo, and orphan cleanup unlinked a symlink candidate
by its target's age.

Fix in the same sole authority: finite-float strict parse,
indent exact 0-8/None, exception text/errno via descriptors
(hooks never run), exact Lock/RLock types, shared principals
shape judgement load+save (extra keys refused), lexists
non-regular principals/document paths fail closed, non-blocking
regular-file bounded reads, orphan cleanup lstat-regular only
capped at 1000. Raw storage-error text retention is the prior
tested口径, unchanged.

Guard `tests/test_atomic_check_b_20261227.py` red 5 + fifo hang
-> green 7. Narrow regression atomic a/b/write 18 passed;
five24/25 + storage-failure combo 63 passed / 8 red, all
`error_types` missing in the sparse `--noconftest` tree
(environment, CI terminal authoritative). Ruff F,E9 clean.
Residual/unverified unchanged from首批.

## 续批 c (same day)

Residual probes (temp dirs only) proved: secret/bidi/invisible
principal and label text rode into stores and error messages,
padded principal spellings (`" alice"`) split one identity into
two principals-store rows, exception text echoed secret/bidi and
joined unbounded args before the 500-char slice, an evil str
errno name ran its eq hook, Windows alias/reserved file names
(trailing dot/space, ADS colon, CON/NUL/COM/LPT stems) passed
path judgement, orphan cleanup matched an empty/path-shaped
target, JSON payload/loads accepted unbounded strings (a loaded
shape could also brick the next save), a decode error surfaced
raw, and `fsync_directory` silently skipped trailing-slash/root
directories.

Fix in the same sole authority: principal canonical strip +
secret/invisible refusal (ZWNJ/ZWJ kept), label and its default
both judged, encoding raw-length first, exception text sliced
before joining with secret parts dropped and invisible chars
neutralised, exact errno name, Windows alias/reserved path
refusal, orphan target exact name shape, JSON 32MiB char budget
both ways with load/resave plain-shape consistency, neutral
decode `ValueError`, directory-shaped fsync paths accepted,
principals store canonical keys only capped at 100k rows.
Secret-shape judgement delegates to
`session_value.secret_shaped_text`; no second判定.

Guard `tests/test_atomic_check_c_20261227.py` red 5 -> green 5.
Narrow regression atomic a/b/c/write 23 passed; glob +
backend-five10/19/24/25 combo 71 passed / 12 red, stash
baseline same 12 red (sparse tree missing sidecar, environment)
— all `--noconftest` under load, CI terminal authoritative.
Ruff F,E9 clean. Residual/unverified unchanged from首批.
