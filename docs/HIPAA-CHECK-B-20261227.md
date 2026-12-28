# HIPAA-CHECK-B 20261227

Scope: medical residual exact/secret/unbounded and consistency
shapes. Compliance-check-b (minimum-necessary/BAA/Security Rule/
breach shapes), hipaa-check (log filters/rows, record store,
unauthorized bookkeeping, control id/implementation, breach
pending/downgrade), compliance-check-c (registry) and grant PHI
authorization already judged, not redone. Probe first, temp dir
only. Judgement stays with the existing sole authority
`src/common/compliance_value.py`; this batch fixes consumption
consistency in `src/compliance/hipaa.py`, no second judge.

Defects fixed (probe-proven):
1. Self-authorization: a stranger could `authorize_user` themself
   PHI access. Now self-grant refused (record creator excepted);
   the creator, previously denied VIEW while `_can_modify`
   trusted them, is a legitimate accessor.
2. Fake authorized log: `record_access(authorized=True)` trusted
   the caller for a stranger, logging authorized and updating
   record metadata. Now authorized derives from `check_access`;
   a view-only grant does not fake an authorized export.
3. Breach duty cleared without basis: reclassify to
   not-a-breach/low-probability with no risk assessment, or RCE
   exception for unsecured PHI, cleared notification. Now RCE
   requires secured/encrypted PHI, low/not-a-breach requires a
   judged risk assessment. Media notification fired at exactly
   500; rule is more than 500, now `> 500`.
4. Tampered `notification_required` decided pending/notify:
   False hid a confirmed breach, True let an RCE record notify.
   Now the duty derives from exact classification only.
5. BAA: already-expired agreements signed; not-yet-effective
   agreements read expiring; a string status re-terminated.
   Now sign requires expiration in the future, expiring requires
   effective, status must be the exact enum.
6. Security Rule: a duplicate normalized control id overwrote
   the real control; an implemented row with no implementations
   counted. Now first id wins, implemented requires judged
   implementations.
7. Unbounded storage: role/purpose profiles, evaluations and
   access logs grew without bound; record/BAA/breach stores
   likewise. Now profiles cap 1000 keys, evaluations/logs keep
   newest 10000, stores cap 10000 rows.

Residual: stock bad rows are read-cleaned/skipped, never
rewritten or deleted here (Hughes approved deletion with
backup + list + CI-green round). Unverified: CI terminal
state, full conftest suite, resident old tree, Windows real
machine, real accounts.
