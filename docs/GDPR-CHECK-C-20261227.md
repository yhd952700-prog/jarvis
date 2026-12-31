# GDPR-CHECK-C 20261227

Scope: GDPR residual consistency shapes. First batch + b batch
(DSR/processing/DPIA/breach/privacy-by-design lifecycle, exact/
secret/unbounded, identity-mismatch stores, terminal mutation)
and consent/privacy/compliance judging already done, not redone.
Probe first (temp directory only, fake values); guard red 5 on
the base tree, green 5 after the fix.

Sole shape authority remains `src/common/compliance_value.py`
exact judging; this batch fixes `src/compliance/gdpr.py`
consumption consistency, no second judging.

Defects fixed (probe-proven):
1. Future breach detection: `detected_at` ten years ahead was
   stored, pending, and subjects could be "notified" before
   detection. Now future detection falls back to now on write;
   a tampered future-detected row is not pending and cannot be
   notified yet.
2. Pending notifications hid real duties: NOTIFIED/RESOLVED
   status with no authority notification vanished from pending,
   and a flag-only `supervisory_authority_notified=True` with no
   timestamp both hid the duty and blocked recording it. Now
   notification is proven only by flag + judged timestamp (not
   before detection, not future); pending includes
   detected/assessing/notified/resolved unproven rows, and a
   real notification can still be stamped over a flag-only
   tamper (subjects likewise).
3. Processing future end: `ended_at` ten years ahead via update
   silently deactivated the record; ending before the (future)
   start was accepted; tampered duplicate categories counted
   50x in the Article 30 report. Now future ended_at is not
   applied, end-before-start is refused, report categories are
   deduped per record.
4. DSR future submission: a future-submitted request read
   overdue and could be processed/completed/rejected before it
   was submitted; deadline before submission read overdue;
   empty response completed a request. Now future submission
   gates all transitions and overdue, deadline must not precede
   submission, completion requires a real response text.
5. Consent double-count: the same history under a whitespace
   variant user key counted expired consents twice; a withdrawn
   row with no withdrawal timestamp presented withdrawn_at=None.
   Now expired reads dedupe by consent_id, withdrawn rows
   normalize the missing timestamp to grant time on read.
6. Checklist/DPIA: marking a checklist whose project/reviewer
   was secret-shaped succeeded; DPIA risk levels accepted
   arbitrary text ("banana"). Now checklist identity fields are
   judged on mark, DPIA likelihood/severity/overall must be
   judged risk levels.

Residuals: stored bad rows cleaned/skipped on read, not rewritten
or deleted (Hughes approved deletion needs backup + list +
CI-green round); empty consent scope keeps purpose-level meaning;
DPIA draft-to-completed and breach close-from-detected keep
existing contracts. Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, real accounts.
