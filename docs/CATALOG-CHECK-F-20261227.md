# CATALOG-CHECK-F 2026-12-27

Scope: catalog residual shadow/invisible/host/bounds shapes;
first/b/c/d/e judged surfaces not redone. Judgement stays with
sole authority `src/common/catalog_value.py` (numeric host
delegates `discovery_value.numeric_host_ok`, secret shape
delegates `session_value.secret_shaped_text`).

## True defects fixed (probe first, temp dir only)
1. Shadow identity: NBSP/ideographic-space and whitespace-run
   spellings were two labels, splitting capability/task/preset
   keys. `label_or_none` now NFC + Zs folding + run collapse,
   so shadow duplicates converge/reject downstream.
2. Noncharacters (U+FDD0-FDEF, U+FFFE/FFFF) and pure combining
   marks / pure ZWJ rode as labels; now refused / no substance.
   ZWNJ/ZWJ legitimate names retained.
3. Space/NBSP-split secret bypassed exact secret shape; now
   compacted spelling judged too.
4. capabilities doc promised a set, code refused it; exact
   set/frozenset now judged in deterministic sorted order.
5. base_url host shape: empty/hyphen-edge labels, %-encoded
   hosts, numeric garbage (999.999.999.999) and port 0 rode as
   DNS names; now judged, localhost/IP/LAN/trailing dot kept.
6. Garbage bounds widened: inf timeout high accepted 1e308,
   negative low a negative timeout; bounds now finite,
   0 <= low, high <= 86400. Pricing amount capped 1e12,
   -0.0 canonical 0.0.

## Verification
Guard `tests/test_catalog_check_f_20261227.py` red 4 -> green 4.
Narrow regression catalog all batches + model-f + task-c
37 passed (`--noconftest`, high load; CI is terminal).
Ruff F,E9 clean. Tests zero deletion.

Residual: stored bad rows read-cleaned, not rewritten/deleted
(Hughes approved deletion; backup + list + CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
