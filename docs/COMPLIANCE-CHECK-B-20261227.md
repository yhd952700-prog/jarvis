# COMPLIANCE-CHECK-B 20261227

Scope: HIPAA residual (minimum-necessary, BAA, Security Rule
status/list, breach manager) + PCI DSS residual (controls read,
vulnerability, access review, SAQ, report, CDE store). Compliance
first batch (GDPR/SOC2/ISO), gdpr-check, registry/evidence, HIPAA（HUMAN DECISION REQUIRED：未认证，非合规声明）
PHI access, PCI CDE inventory/mark-implemented already judged, not
redone. Probe first, temp dir only.

Sole authority extended: `src/common/compliance_value.py` exact
shapes (text/id/count/epoch/enum/enum-list/str-list/text-dict,
danger flag, exact answer; secret-shaped text refused, evil
subclass hooks never run). Exact-store identity now exact str.

Defects fixed (probe-proven):
1. Minimum-necessary: container/unhashable role/purpose crashed,
   garbage type read compliant, bare-string fields stored raw,
   garbage profile overwrote valid profile, tampered string
   profile crashed. Now judged, garbage never compliant,
   justification never echoes input, tampered profiles grant
   nothing.
2. BAA: container entity/phi/services rode in, unhashable get
   crashed, terminated BAA resurrected by sign, signed re-signed,
   container termination reason rode in notes, tampered rows
   crashed active/has and inflated list. Now judged create,
   lifecycle pending/under-review -> signed -> terminated once,
   tampered rows skipped, only exact signed+dates active.
3. Security Rule: tampered control rows crashed status/list,
   "false" implemented inflated, container category rode in
   status, tampered evidence string crashed mark. Now sanitized
   judged rows, only exact True implemented, evidence judged.
4. HIPAA breach: container description/phi rode in, string/
   negative counts stored, "false" unsecured stored raw, future/
   garbage detected_at accepted, garbage classification/risk
   stored, notify overwrote timestamps, tampered pending rows
   crashed. Now judged report/classify, only exact False clears
   unsecured/notification danger flags, media flag from judged
   count, notify-once.
5. PCI controls/vuln/access: unhashable ids crashed, garbage goal
   matched, "false" implemented inflated, tampered rows crashed
   list/report, string/negative/NaN counts stored and crashed
   sums, garbage/future dates won latest/quarterly, remediated
   "false" cleared open vulnerabilities. Now judged everywhere,
   only exact True implemented/remediated, latest/quarterly only
   judged non-future dates.
6. SAQ/report: container question crashed, duplicate question
   overwrote answers, "false" answer read Yes 100%, garbage SAQ
   type matched, tampered rows crashed percentages/report. Now
   judged, duplicate refused, only exact bool answers, report
   sums/dates judged, tampered managers read empty counterparts.

Residuals: stored bad rows skipped on read, not rewritten/deleted
(Hughes approved deletion needs backup+list+CI-green round);
dataclass direct construction/post-assignment remain existing
surface. Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real accounts/audit.
