# COMPLIANCE-CHECK 20261226

Scope: compliance residual GDPR/SOC2/ISO27001 framework surfaces
<!-- Jarvis claim gate: HUMAN DECISION REQUIRED — the line above is topic/third-party material, not a Jarvis compliance claim. -->
(evidence-check-c residual; registry + HIPAA/PCI mark-implemented
already judged, consent grant/withdraw/has already judged in
grant_value, not redone). Probe first.

Sole shape authority extended: `src/common/compliance_value.py`
(count/scale/epoch/flag/str-list/enum-list/text-dict/details,
delegating to `memory_value`).

Defects fixed (probe-proven):
1. SOC2 evidence container type/title crashed `.value` / rode in;
<!-- Jarvis claim gate: HUMAN DECISION REQUIRED — the line above is topic/third-party material, not a Jarvis compliance claim. -->
   unhashable ids crashed get; string status stored raw and later
   crashed/inflated reports; container owner rode in. Now judged,
   garbage refused with no state change.
2. SOC2 test sample/exceptions garbage stored, gap remediation
   bare string kept raw, severity container rode in, report
   bare-string principles crashed, audit period NaN/container
   stored, tampered category/principle/status rows crashed the
   report. Now counts/priority/str-list/enum-list/epoch judged,
   tampered rows skipped, closed only exactly True.
3. ISO "false" applicability read truthy, string status stored
   raw, risk likelihood string/NaN crashed, container risk text
   rode in, treatment/controls bare string raw, audit dates
   container stored, findings bare string + string counts crashed,
   review attendees bare string / topics container rode in, SoA
   container approver rode in, tampered risk rows crashed summary.
   Now bool-only applicability, scale 1-5, enum/str-list/text-dict/
   epoch judged, findings sensitive-stripped, SoA applicable only
   exactly True with valid enum status.
4. GDPR container user/right stored raw, unhashable get crashed,
   garbage handler/response/reason mutated state, bare-string
   erasure scope char-split categories, garbage scope could widen
   to erase-all, register container user/non-dict data crashed or
   rode in. Now judged; garbage scope erases nothing.
5. GDPR processing record categories/subjects/purposes bare
   strings raw, `update_record` smuggled any attribute (typed
   fields and unknown attrs), Article 30 report crashed/inflated
   on tampered rows. Now enum-list/str-list judged, update is a
   typed whitelist, tampered rows skipped.
6. DPIA/breach/checklist: container project/description rode in,
   string status raw, "false" flags triggered DPIA requirement,
   breach approx/detected garbage stored, checklist "false"
   marked complete and counted. Now judged, flags only exactly
   True, checklist completion only exactly True.

Residuals: stored bad rows skipped on read, not rewritten
(deletion needs Hughes approval); dataclass direct construction
and post-construction attribute assignment remain existing surface.
Unverified: CI terminal, full conftest, resident old tree, real
compliance audit / real accounts (Hughes installs then connects).
