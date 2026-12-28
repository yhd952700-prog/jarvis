# RESOURCE-CHECK 20261228

Resource residual shapes; quota/limit a-d judged surfaces not redone.
Probe first (temp only), guard `tests/test_resource_check_20261228.py`
red 5 -> green 5. Judgement stays with existing authorities:
limit_value (owner/purpose/metadata), money_amount (quota numbers),
TS resource-steward core (pressure/throttle verdicts).

Defects fixed:
1. Allocation id was 8 hex chars (32 bits): a collision silently
   overwrote a live allocation and leaked its reserved bucket.
   Full uuid hex, unique in the table.
2. `Quota.utilization` overflowed to inf for huge buckets;
   `stats()` totals summed to inf. Both saturate finite.
3. `get_usage` echoed live mutated allocations (shadow owner,
   secret purpose/metadata) and raw quota owner. Judged snapshot
   copies only.
4. Steward weight facts: evil int/float subclass hooks fabricated
   the weight, giant int crashed `throttle_decision` outside its
   try, evil/overlong weight text crossed IPC unbounded. Exact
   types, bounded text, giant int saturates to a finite same-sign
   fact (TS core still judges thresholds).
5. `pressure()` never-throw contract broken by malformed core
   verdict (KeyError) and giant sample (OverflowError). Sample
   facts exact finite else sampling-unavailable; malformed
   verdict fails closed strained.
6. TS core: fullwidth shadow "heavy" read normal and dodged the
   throttle. NFKC one identity, bounded scan.

Validation: guard 5 passed; narrow regression resource kernel +
steward + dual-engine steward 61 passed (`--noconftest`, high load
labelled, CI is terminal); ruff F,E9 clean; tests zero deleted;
premerge script not in tree, not run honestly.
Residual: stored bad rows not rewritten/deleted (Hughes approved
deletion needs backup+list+CI-green round). Unverified: CI
terminal, full conftest, resident old tree, Windows real machine.
