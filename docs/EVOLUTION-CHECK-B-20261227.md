# evolution-check-b 20261227

Residual exact/secret shapes after evolution-check 20261226.
Probe first (temp only), all confirmed before fixing.

## True defects fixed
1. Evil str strip()/lower() turned category core_code into
   preference: LOW tier, approve/deploy with no owner approval,
   rehearsal, or deploy gate. Category/identity/text now exact str
   only, secret-shaped/bidi text rejected (experiment_value).
2. Evil-eq deploy_gate_status read as approved and skipped the HIGH
   deploy gate (APPLIED, no gate creator). Gate status now exact
   str returning the canonical literal.
3. Gate decision applied with empty approval_id; evil decision
   strip()/lower() turned rejected into approved. Approval id must
   match the pending card exactly; decision exact text only.
4. Evil rehearsal/judgement dict get() hooks passed rehearsal /
   faked verdict. Exact dict only; cleaning via export_value with
   bounded text (secret values stripped, 100k strings dropped).
5. Golden decision property hooks crashed deploy and echoed secret;
   evil-eq state allowed. Safe getattr, exact state literal.
6. Evil float/int __float__ swapped metrics (1.0 -> 999); evil list
   swapped rehearse argv. Exact int/float/list/str only.
7. Store duplicate-key JSON last-wins read a fake APPLIED row;
   unbounded/symlink-following load. Bounded 16MiB strict JSON,
   O_NOFOLLOW.
8. Secret-shaped description/proposed_change/proposer rode list and
   history; tampered experiment rows crashed list; engine rehearse
   timeout unbounded (1e18); evil PathLike store_path; benchmark
   counts evil ints. All judged fail-closed.

## Verification
Guard tests/test_evolution_check_b_20261227.py red 6 -> green 6.
Narrow regression (--noconftest, high load, CI terminal): see journal.
Stored bad rows read-cleaned/skipped, not rewritten or deleted
(Hughes approved deletion batch: backup + list + CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
