"""HD-05 — end-to-end verifier (fail-closed).

Verifies an :class:`EvidenceBundle`: the manifest digest matches, the timestamp
token verifies under the configured provider, and any attached signature
verifies. Verification is fail-closed — any error (including an unexpected
exception during verification) is recorded as a failure and ``ok`` becomes False.
"""
from __future__ import annotations
from src.common.hash_chain import canonical_bytes as _canonical
from src.common import security_evidence_value as _sev

from typing import Optional

from .interfaces import (
    EvidenceBundle,
    Signer,
    TimestampProvider,
    TrustAnchor,
    EvidenceVerificationResult,
    EvidenceBundleVerifier,
    artifact_digest,
)


class EvidenceVerifier(EvidenceBundleVerifier):
    """Verifies bundles end-to-end. Holds the provider (and optional signer)
    needed to check the embedded trust proofs. Concrete impl of :class:`EvidenceBundleVerifier`.

    Root-of-trust honesty: a bundle whose timestamp is ``self_attested`` verifies
    cryptographically but is NOT independently rooted. ``verify_bundle`` surfaces
    this via :attr:`EvidenceVerificationResult.self_attested` and a recorded check, so the
    result can never be silently presented as production-grade / independently
    verified.
    """

    def __init__(self, provider: TimestampProvider, signer: Optional[Signer] = None):
        self._provider = provider
        self._signer = signer

    def verify_bundle(self, bundle: EvidenceBundle,
                      anchor: Optional[TrustAnchor] = None) -> EvidenceVerificationResult:
        res = EvidenceVerificationResult(ok=True)
        if not isinstance(bundle, EvidenceBundle):
            return res.with_failure("evidence bundle shape invalid")
        canonical = None
        try:
            canonical = _canonical(bundle.manifest)
        except (ValueError, TypeError, UnicodeDecodeError) as exc:
            return res.with_failure(f"manifest is not serializable: {exc}")

        res.with_check("artifact_digest")
        if artifact_digest(canonical) != bundle.artifact_digest:
            res.with_failure("artifact digest mismatch (manifest altered after sealing)")

        res.with_check("timestamp")
        try:
            if not _sev.verified_judged(self._provider.verify(
                    canonical, bundle.timestamp, anchor=anchor)):
                res.with_failure("timestamp token invalid for this artifact")
        except Exception as exc:  # fail-closed: never let a verify error look like success
            res.with_failure(f"timestamp verification error: {exc}")

        # Honesty flag: a self-attested timestamp is verified, but not independent.
        if bundle.timestamp.self_attested is not False:
            res.self_attested = True
            res.with_check(
                "timestamp.self_attested=True (issuer==verifier; not independently "
                "anchored — must NOT be presented as production-grade)"
            )

        if bundle.signature is not None:
            res.with_check("signature")
            if self._signer is None:
                res.with_failure("bundle carries a signature but no signer is configured")
            else:
                try:
                    sig_ok = _sev.verified_judged(
                        self._signer.verify(canonical, bundle.signature))
                except Exception as exc:  # fail-closed
                    sig_ok = False
                    res.with_failure(f"signature verification error: {exc}")
                if not sig_ok and not any(
                        "signature verification error" in f
                        for f in res.failures):
                    res.with_failure("signature invalid for this artifact")

        return res
