# GDPR-CHECK 20261227

Scope: GDPR residual surfaces — data-subject request, processing
records (Article 30), DPIA, breach, privacy-by-design lifecycle and
tampered store/row shapes. Consent (consent-check-c), privacy and
compliance-check shape judging already done, not redone. Probe first
(temp directory only, fake values).

Sole shape authority extended: `src/common/compliance_value.py`
(exact store get/values, risk level, erasure count/category;
secret shape delegated to `redaction.contains_secret`).

Defects fixed (probe-proven):
1. Terminal DSR states resurrectable: completed could be rejected,
   rejected processed/completed, completed completed again with a
   new response. Now process only from pending, complete/reject
   only from pending/processing.
2. Complete with evil exported data mutated status before the
   cleaning crash (secret in exception). Now data judged before
   any mutation; garbage returns False, request stays pending.
3. Tampered stores fabricated rows (evil dict get returned another
   user's request), list/overdue crashed on garbage rows. Now
   exact store/row identity judging everywhere; garbage skipped.
4. Erasure evil `__len__` crashed mid-erase with secret echo and
   secret-shaped category names rode the erased report. Now counts
   from exact containers only, secret categories erased but never
   reported by name.
5. Processing end overwrote ended_at and update resurrected ended
   records (`ended_at=None`); Article 30 crashed on evil category
   lists. Now end-once, no resurrection, exact bounded categories.
6. DPIA completed could return to draft (completed_at stale) or
   re-complete overwriting completed_at. Completed is terminal.
7. Breach closed could be resolved/notified/assessed back to
   assessing; repeat notifications overwrote timestamps; evil-eq
   risk level read medium/high into pending notifications. Now
   closed terminal, notify-once, exact risk text.
8. Privacy-by-design fake completion: 1 of 15 required items read
   100% and completed. Now denominator/completion are the required
   set; extra keys never count; exact checklist/items only.

Residuals: stored bad rows skipped on read, not rewritten/deleted
(Hughes approved deletion needs backup + list + CI-green round);
returned records remain live aliases (existing contract, direct
attribute assignment is the declared existing surface).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
