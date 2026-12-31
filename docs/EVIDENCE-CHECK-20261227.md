# EVIDENCE-CHECK 20261227

Scope: dual-engine evidence_chain adapter residual surface
(envelope/build/unwrap/client/sidecar/judge) plus verdict
backfill in judge_evidence. Evidence-chain source/claim
shapes (evidence_value), HD-05 bundle shapes
(security_evidence_value) and compliance evidence
(compliance_value) already judged, not redone. Probe temp
only, fake transport/judge.

Judgement extends the sole authority
`src/common/evidence_value.py`; envelope/method/params/error
shapes delegate to `failure_value`, no second copy. TS core
unchanged.

Defects fixed (probe-proven):
1. Container space repr (secret included) and 100k space rode
   into the IPC envelope. Now bounded single token, garbage
   reads `global_legacy`, garbage build Space refused.
2. Unhashable method crashed, unknown method echoed, bare
   params crashed, secret params rode into the request. Now
   all judged fail-closed, secret keys dropped.
3. Non-mapping response crashed unwrap, container error
   name/message rode repr into the raised error. Now neutral
   judgement, true TS refusal still typed with reason,
   params cleaned.
4. Transport/sidecar exceptions echoed raw text, garbage
   envelope reached the sidecar, non-mapping outcome
   crashed. Now type name only, garbage zero sidecar reach,
   malformed fail-closed.
5. Verdict backfill unjudged: fake `supported` with no valid
   evidence, container tiers, counts 999, conflict
   topic/value/claim indices -1 wrapping, container
   run_reason and extra secret keys rode through;
   non-mapping verdict crashed. Now only the exact TS shape
   consistent with staged facts (tiers, per-claim
   status/guard/valid indices, conflict groups, counts
   tally, run status/reason precedence); garbage neutral
   contract refusal. Garbage facts (container
   host/provider/topic/value/stance, non-bool valid/contains)
   reject before IPC, never stringified.

Verification: guard red 4 -> green 5; narrow regression
guard + dual evidence + evidence chain + evidence a/b/c
35 passed (`--noconftest`, high load labelled, CI terminal
authoritative), true TS oneshot included; ruff F,E9 clean.

Residuals: stock bad rows read-cleaned/skipped, not
rewritten or deleted (Hughes approved deletion, needs
backup + list + CI-green round; this line deleted no data).
Unverified: CI terminal, full conftest, resident old tree,
Windows, real account.
