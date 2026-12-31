# Legal-hold check 2026-12-26

Baseline integration b8f0f99a4. Retention-check covered the
registry shape/TTL/aliasing and metadata hold guard at purge;
this batch covers the remaining legal-hold surfaces. Shape
judgement extends the sole authority
`src/common/retention_value.py` (`retention_days_or_none`,
`hold_scope_or_none`, `nonempty_text_or_none`). Probes first;
guard tests `tests/test_legalhold_check_20261226.py` red 7 ->
green 7.

## True defects fixed
1. Audit-trail legal hold was decorative: `apply_retention`
   ignored `legal_hold` entirely and deleted held events
   (probe: hold policy, retention_days=0, event removed).
   Any held policy now deletes nothing; a second non-hold
   policy does not lift it. Policy shape judged at
   construction (negative horizon deleted fresh events,
   `legal_hold="false"` rode as truthy string, garbage
   severity/archive stored as configured); garbage policy
   refused by manager/add; post-construction mutation into
   garbage fails closed at apply time.
2. Global scope case variants silently protected nothing:
   `scope="GLOBAL"` held only a record literally named
   GLOBAL. Case variants of the reserved word normalize to
   `global` (fail-closed for a record named e.g. `Global`).
   Empty reason/placed_by refused (unattributable hold);
   `expires_at <= placed_at` refused (already inactive at
   placement).
3. Audit export bare-string hold id read as its characters:
   `legal_hold_ids="evt-1"` marked the held event unheld.
   Bare string is one hold via `hold_ids_or_none`; garbage
   ids/events/non-string keys/cyclic or non-finite values
   raise ValueError instead of TypeError/AttributeError
   mid-export.
4. `retention_due` garbage widened deletion: negative days
   made future events due, bool/float days coerced, NaN/str
   timestamps crashed, huge days OverflowError, `now=0`
   read as wall clock. Now true only when provably due;
   garbage hold flag (e.g. `"false"`, `1`) fails closed
   never due, never truthy-coerced.

## Residuals
- Legal-hold registry remains volatile in-process
  (documented latent defect; durability is the retention
  owner's wiring decision / Hughes policy, not changed).
- Metadata-hold archive remains copy-only preservation
  (purge already blocked); not reclassified here.
- Stored bad rows are not rewritten (deletion needs Hughes
  approval). CI terminal is proof for full-conftest runs
  (host load, `--noconftest` labelled).
