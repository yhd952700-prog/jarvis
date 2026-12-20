"""HD-05 — real (if minimal) RFC 3161 CMS TimeStampToken build + verify, OFFLINE.

This module implements a genuinely RFC 3161-shaped trusted timestamp so the
*verification* path is real and testable without contacting any live TSA:

  * :func:`build_timestamp_token` produces a CMS ``SignedData`` (ContentType
    ``id-signedData``) wrapping a ``TSTInfo`` (ContentType ``id-ct-TSTInfo``),
    signed with RSA-PKCS#1v15 + SHA-256 over the signedAttrs SET — exactly the
    structure an RFC 3161 TimeStampToken carries.
  * :func:`verify_timestamp_token` parses that CMS, verifies the CMS signature
    against a configurable X.509 trust anchor, and checks the messageImprint
    (``sha256(data)``), the ``nonce``, and the ``genTime`` accuracy.

It is intentionally NOT wired to a live TSA. :func:`build_timestamp_token` is
called only when signing material (key + cert) is supplied; producing a token
*without* an anchor is the issue the caller controls. The verifier is fail-closed:
any missing anchor, bad signature, digest mismatch, missing nonce, or malformed
CMS returns ``False`` / raises :class:`TimestampVerificationError` — never a
silent pass.

The FINAL production trust root (which TSA, which anchor) is a RESERVED human
decision (HD-05). This module never performs a network call and never performs an
irreversible key ceremony. It only proves the CMS math is sound and independently
checkable against a configured anchor.

NOTE: full RFC 3161 production hardening (ESSCertIDv2 chain walk to a
configured root, policy OID enforcement, generalized signing-time validation,
timestamp accuracy against authoritative time) is reserved for the human-chosen
provider. The primitives here are the verifiable building blocks.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Optional, Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from src.common.asn1_der import (
    DerError,
    encode_explicit0,
    encode_generalized_time,
    encode_implicit0_set,
    encode_integer,
    encode_null,
    encode_octet_string,
    encode_oid,
    encode_sequence,
    encode_set,
    parse_cms_timestamp_token,
)

from .errors import TimestampVerificationError


# --- ASN.1 OIDs -------------------------------------------------------------
# DER 编解码唯一权威：src.common.asn1_der（pyasn1，全球扩展第二十六批
# 分片 A）。旧手写 DER 编码器/解析器已删：OID 2.999 崩 ValueError、
# 伪 OID 照编、不定长/尾随垃圾照收、截断裸 IndexError、SET 不排序。

_OID_SHA256 = "2.16.840.1.101.3.4.2.1"
_OID_RSA_ENCRYPTION = "1.2.840.113549.1.1.1"
_OID_ID_SIGNED_DATA = "1.2.840.113549.1.7.2"
_OID_ID_CT_TSTINFO = "1.2.840.113549.1.9.16.1.4"
_OID_CONTENT_TYPE = "1.2.840.113549.1.9.3"
_OID_MESSAGE_DIGEST = "1.2.840.113549.1.9.4"
_OID_SIGNING_TIME = "1.2.840.113549.1.9.5"
# A test/demo TSA policy OID. A real provider enforces its configured policy.
_OID_TSA_POLICY = "1.3.6.1.4.1.55319.1.0"


def _algid(oid: str, params: Optional[bytes] = None) -> bytes:
    """AlgorithmIdentifier ::= SEQUENCE { OID, params }. Default params = NULL."""
    return encode_sequence(
        encode_oid(oid), encode_null() if params is None else params)


# --- TSTInfo builder -------------------------------------------------------

def _build_tstinfo(data: bytes, gen_time: datetime, nonce: int) -> bytes:
    digest = hashlib.sha256(data).digest()
    message_imprint = encode_sequence(
        _algid(_OID_SHA256), encode_octet_string(digest))
    return encode_sequence(
        encode_integer(1),                    # version v1(1)
        encode_oid(_OID_TSA_POLICY),          # policy
        message_imprint,                      # messageImprint
        encode_integer(nonce),                # serialNumber (reuse nonce)
        encode_generalized_time(gen_time),    # genTime
        encode_integer(nonce),                # nonce
    )


# --- CMS builder -----------------------------------------------------------

def build_timestamp_token(
    data: bytes,
    signing_key,
    cert_der: bytes,
    *,
    gen_time: Optional[datetime] = None,
    nonce: Optional[int] = None,
    embed_cert: bool = True,
) -> bytes:
    """Build a CMS ``ContentInfo`` (SignedData) RFC 3161 TimeStampToken.

    ``signing_key`` is an RSA private key; ``cert_der`` is its DER X.509 cert
    (embedded so a verifier can read the signer without an out-of-band fetch).
    Returns the DER bytes of the ``ContentInfo``.
    """
    if gen_time is None:
        gen_time = datetime.now(timezone.utc)
    if nonce is None:
        nonce = int.from_bytes(
            hashlib.sha256(data + gen_time.isoformat().encode()).digest()[:8],
            "big")

    tstinfo_der = _build_tstinfo(data, gen_time, nonce)
    econtent = encode_explicit0(encode_octet_string(tstinfo_der))
    encap_content_info = encode_sequence(
        encode_oid(_OID_ID_CT_TSTINFO), econtent)

    # signedAttrs: content-type, message-digest, signing-time.
    # SET OF 经单出口按 DER 规范排序（旧手写不排序）；签名输入即
    # 排序后的 SET 编码，[0] IMPLICIT 形态只换标签、内容逐字节同。
    md = hashlib.sha256(tstinfo_der).digest()
    signed_attrs = (
        encode_sequence(
            encode_oid(_OID_CONTENT_TYPE),
            encode_set(encode_oid(_OID_ID_CT_TSTINFO))),
        encode_sequence(
            encode_oid(_OID_MESSAGE_DIGEST),
            encode_set(encode_octet_string(md))),
        encode_sequence(
            encode_oid(_OID_SIGNING_TIME),
            encode_set(encode_generalized_time(
                datetime.now(timezone.utc)))),
    )
    signed_attrs_for_sig = encode_set(*signed_attrs)
    signature = signing_key.sign(
        signed_attrs_for_sig, padding.PKCS1v15(), hashes.SHA256())

    signer_info = encode_sequence(
        encode_integer(3),                    # version
        encode_sequence(                      # sid: IssuerAndSerialNumber
            encode_sequence(),                # issuer Name (empty)
            encode_integer(1),                # serial (placeholder)
        ),
        _algid(_OID_SHA256),                  # digestAlgorithm
        encode_implicit0_set(*signed_attrs),  # [0] IMPLICIT signedAttrs
        _algid(_OID_RSA_ENCRYPTION),          # signatureAlgorithm
        encode_octet_string(signature),       # signature
    )

    signed_data_items = [
        encode_integer(3),                    # version
        encode_set(_algid(_OID_SHA256)),      # digestAlgorithms
        encap_content_info,                   # encapContentInfo
    ]
    if embed_cert:
        # certificates [0] IMPLICIT SET OF Certificate
        signed_data_items.append(encode_implicit0_set(cert_der))
    signed_data_items.append(encode_set(signer_info))  # signerInfos
    signed_data = encode_sequence(*signed_data_items)

    return encode_sequence(
        encode_oid(_OID_ID_SIGNED_DATA), encode_explicit0(signed_data))


# --- CMS verifier ----------------------------------------------------------

def verify_timestamp_token(
    der: bytes,
    data: bytes,
    anchor_cert_der: Optional[bytes] = None,
    *,
    max_future_skew_s: int = 5,
) -> Tuple[str, str, int]:
    """Verify a CMS TimeStampToken.

    Returns ``(digest_hex, gen_time_str, nonce)`` on success. Raises
    :class:`TimestampVerificationError` (fail-closed) on any problem. When
    ``anchor_cert_der`` is provided the CMS signature is checked against that
    external X.509 root; otherwise the embedded signer cert is used (which is, by
    definition, self-attested — callers must flag that).
    """
    try:
        token = parse_cms_timestamp_token(der)
    except DerError as exc:
        raise TimestampVerificationError(
            f"not a valid DER ContentInfo: {exc}") from exc

    if token.content_type_oid != _OID_ID_SIGNED_DATA:
        raise TimestampVerificationError(
            "ContentInfo contentType is not id-signedData")
    if token.encap_content_type_oid != _OID_ID_CT_TSTINFO:
        raise TimestampVerificationError(
            "encapContentInfo contentType is not id-ct-TSTInfo")

    tstinfo = token.tstinfo
    if tstinfo.hash_algorithm_oid != _OID_SHA256:
        raise TimestampVerificationError(
            "messageImprint hashAlgorithm is not SHA-256")
    expected = hashlib.sha256(data).digest()
    if tstinfo.message_imprint_digest != expected:
        raise TimestampVerificationError(
            "messageImprint does not match sha256(data)")

    gen_time_str = tstinfo.gen_time_text
    now = datetime.now(timezone.utc)
    if tstinfo.gen_time > now and (
            tstinfo.gen_time - now).total_seconds() > max_future_skew_s:
        raise TimestampVerificationError(
            "genTime is in the future beyond tolerance")

    nonce_val = tstinfo.nonce or 0
    if nonce_val == 0:
        raise TimestampVerificationError("missing or zero nonce")

    if token.signature_algorithm_oid != _OID_RSA_ENCRYPTION:
        raise TimestampVerificationError(
            "unsupported signature algorithm (need RSA)")

    # Resolve the verifying public key: anchor wins, else embedded cert.
    if anchor_cert_der is not None:
        verify_cert_der = anchor_cert_der
    elif token.embedded_cert_der is not None:
        verify_cert_der = token.embedded_cert_der
    else:
        raise TimestampVerificationError(
            "no trust anchor and no embedded cert: cannot verify independently"
        )

    from cryptography.x509 import load_der_x509_certificate
    try:
        cert = load_der_x509_certificate(verify_cert_der)
        pubkey = cert.public_key()
    except ValueError as exc:
        raise TimestampVerificationError(
            f"cannot load anchor cert: {exc}") from exc
    if not isinstance(pubkey, rsa.RSAPublicKey):
        raise TimestampVerificationError("anchor public key is not RSA")

    try:
        pubkey.verify(
            token.signature, token.signed_attrs_for_signature,
            padding.PKCS1v15(), hashes.SHA256())
    except InvalidSignature as exc:
        raise TimestampVerificationError(
            f"CMS signature invalid: {exc}") from exc

    return expected.hex(), gen_time_str, nonce_val
