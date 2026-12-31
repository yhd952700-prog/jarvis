# EVIDENCE-CHECK-B 20261226

Scope: HD-05 security/evidence bundle/token/result shapes and
provider verify-result judgement. Evidence-chain source/claim
shapes stay in `evidence_value` (evidence-check); receipt shapes
stay in `receipt_value`.

New sole shape authority: `src/common/security_evidence_value.py`.

Defects fixed (probe-proven):
1. False verified: a provider/signer returning the string
   `"false"` (truthy) verified a bundle in both
   `EvidenceVerifier.verify_bundle` and
   `ManifestEvidenceAdapter.open`. Now only exactly `True`
   counts; signer exceptions fail closed (previously propagated).
2. False independent: a timestamp token with missing
   `self_attested` read as independently attested
   (`bool(d.get(..., False))`). Now only an explicit `False`
   is independent; missing/garbage/`"false"` reads
   self-attested. Same for trust anchors.
3. Garbage shapes crashed or rode: list manifest, numeric
   digest, bare-string timestamp/signature, list alg/dict
   source/numeric token, garbage deserialize, and
   `VerificationResult(ok="false")` truthy. Now judged in
   `__post_init__`/`from_dict`, refused with ValueError;
   `ok` requires exactly True and no failures.
4. Garbage bundle crashed the verifier/adapter instead of
   failing closed; seal accepted a non-object manifest.
   Now fail-closed result / `(b"", False)` / AdapterError.
5. Local/RFC3161 providers: non-bytes data, mutated garbage
   token fields (`ts` list `.encode` crash), list PEM, and
   list provider name crashed. Now judged, fail-closed /
   KeyLifecycleError / UnknownProviderError.

Residuals: stored bundles with legacy shapes are refused on
read, not rewritten (deletion needs Hughes approval); TPM
provider still raises NotImplementedError by design (HD-05).
Unverified: CI terminal, full conftest, resident old tree,
real TSA/TPM. RFC3161 compat tests fail in tools-venv for
missing pyasn1 on parent tree too (env red, not this batch).
