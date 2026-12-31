"""HD-05 — RFC 3161 Time-Stamp Protocol provider (REAL CMS verify, offline-capable).

Unlike phase 1 (which only declared the contract and raised ``NotImplementedError``
for every operation), this provider implements a genuinely RFC 3161-shaped
trusted timestamp:

  * :meth:`timestamp` builds a real CMS ``SignedData`` (``id-signedData``) wrapping
    a ``TSTInfo`` (``id-ct-TSTInfo``), signed with RSA-PKCS#1v15 + SHA-256 over
    the signedAttrs SET — the same structure an RFC 3161 TimeStampToken carries.
  * :meth:`verify` parses that CMS and checks the signature against a configurable
    X.509 trust anchor, plus the messageImprint (``sha256(data)``), the ``nonce``,
    and the ``genTime`` accuracy. The verification logic is REAL and testable
    OFFLINE (no live TSA) against a generated anchor.

WHY NO ``NotImplementedError``:
------------------------------
The verification path is the part that matters for trust, and it is fully
implemented here. Issuing a token still needs signing material; when none is
supplied the provider generates an ephemeral self-signed key+cert so the stack
stays usable offline — but the resulting token is explicitly ``self_attested``.
Contacting a *live* external TSA (HTTP TimeStampReq/TimeStampResp round-trip) is
NOT done here; that is a wiring detail for the human-chosen production provider.

ROOT-OF-TRUST DISCIPLINE (HD-05):
--------------------------------
If no real TSA URL is configured (``tsa_url is None``), every token this provider
issues is **self-attested** (its own key is the "authority") and is flagged
``self_attested=True`` with ``authority`` naming the local anchor. It is VERIFIED
cryptographically but is NOT independently rooted in a third party, so it must
never be presented as production-grade. Only a human decision (HD-05) picks the
real, independently-verified TSA + trust root.

This module never performs a network call on its own.
"""
from __future__ import annotations

import base64
import hashlib
from datetime import datetime, timezone
from typing import Optional

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from src.common.asn1_der import (
    DerError,
    encode_integer,
    encode_null,
    encode_octet_string,
    encode_oid,
    encode_sequence,
    extract_gen_time,
    extract_token_from_response,
    parse_timestamp_request,
)

from .errors import TimestampVerificationError
from .interfaces import TimestampProvider, EvidenceTimestampToken, TrustAnchor, artifact_digest
from . import rfc3161_cms as _cms
from src.common.base64_codec import b64_decode
from src.common import security_evidence_value as _sev


# DER 编解码唯一权威：src.common.asn1_der（pyasn1，全球扩展第二十六批
# 分片 A）。旧短形手写 DER 与按字节搜 0x18 找 genTime 已删。
_SHA256_OID = "2.16.840.1.101.3.4.2.1"


def _pem_cert_to_der(pem: str) -> bytes:
    cert = x509.load_pem_x509_certificate(pem.encode("utf-8"))
    return cert.public_bytes(serialization.Encoding.DER)


class Rfc3161TimestampProvider(TimestampProvider):
    """RFC 3161 (Time-Stamp Protocol) backend — real CMS verify, offline-capable.

    The verification logic is fully implemented and testable offline against a
    generated trust anchor. Issuance works offline too: when no ``signing_key_pem``
    / ``signing_cert_pem`` is supplied, an ephemeral self-signed key+cert is
    generated so the stack remains usable — but such tokens are ``self_attested``.
    """

    def __init__(self, tsa_url: Optional[str] = None, trust_anchor_pem: Optional[str] = None,
                 signing_key_pem: Optional[str] = None, signing_cert_pem: Optional[str] = None):
        # Stored, not used for network: wiring a live TSA (request/response over
        # HTTP) is a detail for the human-chosen production provider (HD-05).
        self.tsa_url = tsa_url

        # Resolve signing material. Prefer explicit key+cert; else generate an
        # ephemeral self-signed key+cert (offline, self-attested).
        if signing_key_pem is not None and signing_cert_pem is not None:
            self._key = serialization.load_pem_private_key(
                signing_key_pem.encode("utf-8"), password=None
            )
            if not isinstance(self._key, rsa.RSAPrivateKey):
                raise TimestampVerificationError("signing_key_pem is not an RSA private key")
            cert = x509.load_pem_x509_certificate(signing_cert_pem.encode("utf-8"))
        else:
            self._key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            cert = _self_signed_cert(self._key)

        self._cert = cert
        self._cert_pem = cert.public_bytes(serialization.Encoding.PEM).decode("utf-8")
        self._cert_der = cert.public_bytes(serialization.Encoding.DER)

        # The trust anchor defaults to our own cert (self-attested). A real
        # provider overrides this with the configured external TSA root.
        self._trust_anchor_pem = trust_anchor_pem or self._cert_pem

    # -- authority / self-attestation --------------------------------------

    @property
    def source_name(self) -> str:
        return "rfc3161"

    @property
    def alg(self) -> str:
        return "rfc3161-cms"

    @property
    def authority(self) -> str:
        """Name of the attesting authority.

        A real TSA host if configured, otherwise an explicit self-attested label
        so callers never mistake the offline mock for a live TSA.
        """
        return self.tsa_url or "rfc3161-self-attested"

    @property
    def is_self_attested(self) -> bool:
        """True when no real external TSA is configured (HD-05 reserved)."""
        return self.tsa_url is None

    def trust_anchor(self) -> TrustAnchor:
        """The trust anchor this provider verifies against (for offline tests)."""
        return TrustAnchor(
            authority=self.authority,
            verifying_pem=self._trust_anchor_pem,
            self_attested=self.is_self_attested,
            source="rfc3161",
        )

    # -- issuer -------------------------------------------------------------

    def timestamp(self, data: bytes) -> EvidenceTimestampToken:
        data = _sev.bytes_judged(data)
        if data is None:
            raise TimestampVerificationError("cannot timestamp non-bytes data")
        """Issue a real CMS TimeStampToken (offline).

        The token is ``self_attested`` iff no real TSA URL is configured. The
        signature is verifiable offline against the trust anchor; the flag is what
        stops anyone presenting a self-attested token as independently verified.
        """
        cms_der = _cms.build_timestamp_token(data, self._key, self._cert_der)
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return EvidenceTimestampToken(
            source=self.source_name, alg=self.alg, ts=ts,
            digest=artifact_digest(data), token=base64.b64encode(cms_der).decode("ascii"),
            pubkey_id=self._cert_thumbprint(),
            authority=self.authority,
            self_attested=self.is_self_attested,
        )

    def _cert_thumbprint(self) -> str:
        return hashlib.sha256(self._cert_der).hexdigest()[:16]

    # -- verifier (REAL, offline-capable) -----------------------------------

    def verify(self, data: bytes, token: EvidenceTimestampToken,
               anchor: Optional[TrustAnchor] = None) -> bool:
        """Verify a CMS TimeStampToken against a trust anchor (fail-closed).

        Provider mismatch (``token.source != "rfc3161"``) is rejected. When
        ``anchor`` is supplied its cert is the external root of trust; otherwise
        the token's embedded signer cert is used (which is, by definition,
        self-attested). Any malformed CMS / bad signature / digest mismatch /
        missing nonce returns False — never a silent pass.
        """
        data = _sev.bytes_judged(data)
        if data is None or not isinstance(token, EvidenceTimestampToken):
            return False
        if token.source != self.source_name:
            return False
        if token.alg != self.alg:
            return False
        if not _sev.token_or_empty(token.token):
            return False
        try:
            cms_der = b64_decode(token.token)
        except (ValueError, TypeError):
            return False
        anchor_cert_der = None
        if anchor is not None:
            try:
                anchor_cert_der = _pem_cert_to_der(anchor.verifying_pem)
            except (ValueError, TypeError, AttributeError):
                return False
        try:
            _cms.verify_timestamp_token(cms_der, data, anchor_cert_der=anchor_cert_der)
            return True
        except TimestampVerificationError:
            return False

    # -- offline, real parts (request shaping, kept for compatibility) ------

    def message_imprint(self, artifact_bytes: bytes) -> bytes:
        """The RFC 3161 messageImprint: SHA-256 of the artifact (raw bytes)."""
        return hashlib.sha256(artifact_bytes).digest()

    def build_timestamp_request(self, artifact_bytes: bytes) -> bytes:
        """Build a valid DER ``TimeStampReq`` (version=1, messageImprint).

        The structure is:
            TimeStampReq ::= SEQUENCE {
                version        INTEGER { v1(1) },
                messageImprint MessageImprint }
            MessageImprint ::= SEQUENCE {
                hashAlgorithm  AlgorithmIdentifier,
                hashedMessage  OCTET STRING }
        This is exactly what a conformant TSA expects (minus optional
        reqPolicy/nonce/certReq, which default sensibly). The digest embedded
        round-trips via :meth:`_extract_message_imprint_digest`.
        """
        digest = self.message_imprint(artifact_bytes)
        algid = encode_sequence(encode_oid(_SHA256_OID), encode_null())
        message_imprint = encode_sequence(
            algid, encode_octet_string(digest))
        return encode_sequence(encode_integer(1), message_imprint)

    def _extract_message_imprint_digest(self, req_der: bytes) -> bytes:
        """Decode the hashedMessage OCTET STRING inside a TimeStampReq.

        经 DER 单出口按 RFC 3161 schema 解析（规范 DER 门）；旧短形
        手写导航对长形/畸形裸 IndexError 或误读，现 fail-closed。
        """
        try:
            parsed = parse_timestamp_request(req_der)
        except DerError as exc:
            raise TimestampVerificationError(
                f"cannot decode TimeStampReq: {exc}") from exc
        if parsed.hash_algorithm_oid != _SHA256_OID:
            raise TimestampVerificationError(
                "messageImprint hashAlgorithm is not SHA-256")
        return parsed.hashed_message

    def parse_response(self, der_bytes: bytes) -> dict:
        """Extractor of ``genTime`` from a TimeStampResp DER.

        经 DER 单出口按 RFC 3161/5652 schema 取 TSTInfo genTime；
        旧面按字节搜 0x18/0x17 会把证书/签名区字节当 genTime 返回，
        现结构门 fail-closed：非 token/Resp 一律
        :class:`TimestampVerificationError`。
        """
        token = extract_token_from_response(der_bytes)
        gen_time = extract_gen_time(token) if token is not None else None
        if gen_time is None:
            raise TimestampVerificationError(
                "no genTime found in TimeStampResp")
        return {
            "genTime": gen_time.strftime("%Y%m%d%H%M%SZ"),
            "time_tag": "GeneralizedTime",
        }


def _self_signed_cert(key: rsa.RSAPrivateKey) -> x509.Certificate:
    """Generate an ephemeral self-signed cert (offline anchor / signing cert)."""
    from cryptography.x509.oid import NameOID

    subject = issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "local-rfc3161-anchor")])
    return (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime(2020, 1, 1))
        .not_valid_after(datetime(2035, 1, 1))
        .sign(key, hashes.SHA256())
    )
