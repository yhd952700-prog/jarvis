# GDPR-CHECK-B 20261227

Scope: GDPR residual exact/secret/unbounded shapes. First batch
(DSR/processing/DPIA/breach/privacy-by-design lifecycle, tampered
store/row) and consent/privacy/compliance shape judging already
done, not redone. Probe first (temp directory only, fake values);
guard red 6 on the base tree, green 6 after the fix.

Sole shape authority: `src/common/compliance_value.py` exact
judging (secret shape delegated to redaction, details snapshot
delegated to `export_value.clean_export_value`). GDPR faces
migrated off the isinstance-based judged_* helpers onto the exact
authority already used by HIPAA/PCI/ISO/SOC.

Defects fixed (probe-proven):
1. Evil str subclass `strip()` fabricated user_id/right/handler/
   checklist key; secret-shaped and bidi text rode user, handler,
   response, controller, subjects, project, breach description,
   assessment and mitigation fields. Now exact bounded text,
   secret/bidi/control refused, names capped at 256.
2. Details evil dict crashed submit with secret echo; secret
   values and 200k text rode request details/exported data. Now
   exact dict only, node/text/int budgets, secret values stripped
   in the bounded plain snapshot. Consent metadata evil dict /
   deleted status field crashed history; now judged via stored
   fields, garbage metadata reads {}.
3. Evil-eq DSR status resurrected a completed request into
   rejected; deleted status crashed gates; huge-int deadline
   OverflowError crashed overdue. Now exact status text via
   stored fields, exact epoch (huge int reads None).
4. Identity-mismatch store rows duplicated in list/report/
   pending (same row under a second key counted twice). Now
   identity-matched store rows only, everywhere.
5. Erasure evil scope (evil list/str) widened to erase-all or
   fabricated a category; evil user-data store fabricated another
   user's export; evil register data crashed. Now exact scope
   selector (garbage never widens, secret selector deletes but is
   never reported), exact store/data only.
6. Processing ended records still mutated via update_record;
   huge-int started/ended OverflowError crashed Article 30/update.
   Now ended records immutable (src/common/compliance_value.py),
   update judges before applying,
   report reads stored fields with exact epoch/text.
7. DPIA completed still accepted risk assessment/mitigation;
   tampered string status transitioned. Now completed immutable
   (src/common/compliance_value.py)
   for assess/mitigate, current status must be an exact enum.
8. Breach evil-eq/tampered status resolved/notified/closed;
   secret consequences/measures rode. Now exact enum status
   gates, secret text refused/dropped, pending identity-matched.

Residuals: stored bad rows skipped/cleaned on read, not rewritten
or deleted (Hughes approved deletion needs backup + list +
CI-green round); returned records remain live aliases (existing
contract); empty erasure scope keeps the existing erase-all
meaning, garbage scope never does; breach notification after
resolved remains allowed (Article 33 duty survives resolution).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
