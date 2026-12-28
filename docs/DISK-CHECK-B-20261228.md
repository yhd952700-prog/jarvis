# DISK-CHECK-B 2026-12-28

Residual disk shapes after disk-check 20261226 (read-only quota
audit, probe ban kept) and health-check-h disk consistency.
Probe-proven in temp dirs first; judgement stays in the sole
authorities (`disk_pressure` adapter flags -> TS core verdict,
`watch_value`, `health_value.judged_disk_usage`).

## Defects fixed

1. Shadow disk-full text missed: fullwidth / NBSP / zero-width
   spellings of "disk full" classified not-disk-full. Adapter
   now folds NFKC, strips format chars (both join forms) and
   collapses whitespace before extracting substring flags.
2. Generic quota false positive: bare "quota exceeded"
   classified API/model quota errors as disk-full, pausing
   non-critical writes. Replaced with "insufficient disk
   space" (six-flag TS contract kept); real EDQUOT text
   "disk quota exceeded" still matches.
3. Tampered `probe_fn` fail-open: non-callable probe returned
   "ok" forever (fabricated ok while degraded; healthy state
   never probed again). `check_once` rebuilds the real
   default probe.
4. Lying monitor subclass: `set_disk_monitor` accepted a
   subclass overriding `degraded` to always-False as the
   singleton authority. Exact type only; tampered singleton
   rebuilt in `get_disk_monitor`.
5. PUA watch dir / error text: private-use, unassigned,
   enclosing, line-separator and noncharacter glyphs rode
   probe dirs and status error text. `watch_value` refuses;
   café/中文 stay legitimate.
6. Float/bool disk usage + zero-total fabrication:
   `judged_disk_usage` accepts exact ints only; gateway
   status, CLI disk probe and health disk snapshot delegate
   to it, so zero/garbage totals read unknown/unavailable,
   never 0% ok/healthy.

## Deployment notes

- API quota errors no longer pause backups; shadow-spelled
  disk-full errors now degrade.
- Subclass disk monitors are refused as singleton.
- PUA probe dirs fall back to the default data dir.

## Unverified

CI terminal, full conftest, resident old tree, Windows real
machine, real quota exhaustion (probe ban), symlinked probe
dir (configured data-dir symlink is legitimate, left as-is).
Stock bad rows not rewritten/deleted.
