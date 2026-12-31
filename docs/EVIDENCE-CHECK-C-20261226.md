# EVIDENCE-CHECK-C 20261226

Scope: compliance registry evidence residual surface
(add/review/list/report/dashboard/activity) plus HIPAA/PCI
mark-implemented evidence appends. Evidence-chain source/claim
shapes stay in `evidence_value` (evidence-check); HD-05 bundle
shapes stay in `security_evidence_value` (evidence-check-b).

New sole shape authority: `src/common/compliance_value.py`
(delegates generic judgement to `memory_value`).

Defects fixed (probe-proven):
1. Bare-string `control_ids="ab"` split per character, linking
   evidence to single-character controls and promoting them to
   `evidence_collected`. Now a bare string is one id; garbage
   entries dropped, duplicates removed, cap 200.
2. False approval: `review_evidence(..., approved="false")`
   (truthy) marked evidence APPROVED, and a container reviewer
   rode in. Now only exactly `True` approves; garbage reviewer/id
   fail closed with no state change.
3. Container title/description/location rode in as evidence and
   into the activity log; unhashable ids crashed get/review.
   Now true-text judgement refuses containers, ids judged.
4. Registration garbage crashed (`framework="gdpr"` string
   `.value`, list control_id) and re-registering a control wiped
   its collected-evidence linkage. Now enum/id judgement
   (string framework accepted), duplicate control refused,
   garbage priority reads medium, garbage owner reads None.
5. Tampered rows crashed or inflated the report: string status
   equals the str-enum and counted as implemented, string
   evidence status crashed `.value`, bare-string frameworks
   crashed. Now only real enum members count, tampered
   framework/status rows skipped, frameworks judged/deduped.
6. `get_activity_log(limit="x")` crashed, negative limit returned
   almost everything. Now limit judged, 0/negative reads empty.
7. HIPAA/PCI mark-implemented appended container evidence
   (sensitive fields riding) and marked implemented. Now garbage
   evidence/details refuse with no state change.

Residuals: stored bad rows are skipped on read, not rewritten
(deletion needs Hughes approval); GDPR/SOC2/ISO framework
<!-- Jarvis claim gate: HUMAN DECISION REQUIRED — the line above is topic/third-party material, not a Jarvis compliance claim. -->
evidence surfaces not in this batch.
Unverified: CI terminal, full conftest, resident old tree,
real compliance audit. `test_security_compliance` 4 red
(MFA x3, XSS strip) reproduce on parent tree (env/pre-existing,
not this batch).
