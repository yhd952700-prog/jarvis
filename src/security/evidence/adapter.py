"""HD-05 — evidence adapter: seals a manifest into a verifiable bundle and opens it.

The adapter is the call-site-friendly front end. It binds a trusted timestamp to
a manifest and (optionally) an independent signature, producing an
:class:`EvidenceBundle`. On open it recomputes the artifact digest from the
*canonical* JSON form of the manifest, so verification is independent of how the
manifest was originally serialized.

Fail-closed: ``open`` returns ``verified=False`` on any failed check (digest
mismatch, bad timestamp, bad signature) — it never reports a bundle as good on a
false basis.
"""
from __future__ import annotations
from src.common.hash_chain import canonical_bytes as _canonical
from src.common import security_evidence_value as _sev

import json
from typing import Optional, Tuple

from .interfaces import (
    EvidenceAdapter,
    EvidenceBundle,
    Signer,
    TimestampProvider,
    artifact_digest,
)


class ManifestEvidenceAdapter(EvidenceAdapter):
    """Seals / opens manifest evidence using a configured timestamp provider."""

    def __init__(self, provider: TimestampProvider, signer: Optional[Signer] = None):
        self._provider = provider
        self._signer = signer

    def seal(self, manifest_bytes: bytes) -> EvidenceBundle:
        raw = _sev.bytes_judged(manifest_bytes)
        if raw is None:
            from .errors import AdapterError
            raise AdapterError("manifest is not bytes")
        try:
            manifest = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            from .errors import AdapterError
            raise AdapterError(f"manifest is not valid JSON: {exc}") from exc
        # Timestamp and digest the CANONICAL form, so verification is independent
        # of how the manifest was originally serialized (matches :meth:`open` and
        # :class:`EvidenceVerifier`). The raw bytes are never bound on their own.
        if _sev.manifest_judged(manifest) is None:
            from .errors import AdapterError
            raise AdapterError("manifest is not a JSON object")
        canonical = _canonical(manifest)
        token = self._provider.timestamp(canonical)
        bundle = EvidenceBundle(
            manifest=manifest,
            artifact_digest=artifact_digest(canonical),
            timestamp=token,
        )
        if self._signer is not None:
            bundle.signature = self._signer.sign(canonical)
        return bundle

    def open(self, bundle: EvidenceBundle) -> Tuple[bytes, bool]:
        if not isinstance(bundle, EvidenceBundle):
            return b"", False
        try:
            canonical = _canonical(bundle.manifest)
        except (ValueError, TypeError, UnicodeDecodeError):
            return b"", False
        digest_ok = artifact_digest(canonical) == bundle.artifact_digest
        try:
            ts_ok = _sev.verified_judged(
                self._provider.verify(canonical, bundle.timestamp))
        except Exception:
            ts_ok = False
        sig_ok = True
        if bundle.signature is not None:
            try:
                sig_ok = self._signer is not None and _sev.verified_judged(
                    self._signer.verify(canonical, bundle.signature))
            except Exception:
                sig_ok = False
        verified = bool(digest_ok and ts_ok and sig_ok)
        return canonical, verified
