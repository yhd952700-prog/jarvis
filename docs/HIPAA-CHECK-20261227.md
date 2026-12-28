# HIPAA-CHECK 20261227

Scope: medical residual surfaces — PHI access-log query/rows,
PHI record store identity, unauthorized-access bookkeeping,
Security Rule control-id/implementation shapes, breach pending /
post-notification classification, breach-window store identity.
Compliance-check-b (minimum-necessary, BAA, Security Rule
status/list, breach-manager shapes, PCI) and grant-check-c (PHI
authorization shapes) already judged, not redone. Probe first,
temp dir only.

Sole authority extended: `src/common/compliance_value.py`
(`compliance_exact_rows`, `compliance_metadata_or_empty`); exact
store/row identity reuses `exact_store_get`, secret-shaped text
refused by the existing exact-text judges.

Defects fixed (probe-proven):
1. PHI log filters: evil-eq user filter leaked every log,
   evil-bool filter crashed echoing, garbage access-type/time
   filters read unfiltered. Now judged filters, garbage reads
   empty.
2. Tampered log rows rode container/secret user/purpose/metadata
   and returned live aliases (caller could flip `authorized`).
   Now sanitized copies, bounded to the newest 10000 rows;
   unauthorized attempts likewise bounded/sanitized.
3. PHI record store: subclass record property crashed check,
   store key/record-id mismatch authorized, evil dict store
   fabricated a record for any id. Now exact store/row/identity.
4. Unauthorized `record_access` incremented access count and
   last-accessed metadata; authorized-user list grew past the
   judged cap. Now only authorized access updates the record,
   list capped at 1000.
5. Security Rule: secret-shaped control id rode status reports;
   bogus implementation name read implemented. Now judged ids,
   implementation must be a known implementation of the control.
6. Breach pending vanished once HHS was notified even though
   individuals were not; post-notification reclassification to
   not-a-breach cleared the duty; notify recorded on
   not-required breaches. Now pending until both notified, no
   downgrade after notification, notify only when required
   (garbage required flag still fails closed as required).
7. Breach window: evil store fabricated a window for any id,
   unhashable id read inside, subclass deadline property crashed
   echoing. Now exact store/id/row fields, exact verdict dict.

Residuals: stored bad rows skipped/sanitized on read, not
rewritten/deleted (Hughes approved deletion needs backup+list+
CI-green round); dataclass direct construction/post-assignment
remain existing surface. Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real
accounts/audit.
