"""Trusted timestamping for Root-of-Trust audit-head attestations (U53 evidence grade).

WHY THIS EXISTS
---------------
``root_of_trust.py`` lets a Root-of-Trust (RoT) key SIGN the audit chain head,
so an external party can verify "this head was attested by the authority that
owns the chain" without trusting the DB. But a RoT signature alone is
*self-asserted in time*: nothing stops an attacker who later compromises the RoT
key from back-dating a forged attestation to "yesterday". A **trusted
timestamp** from an independent Timestamp Authority (TSA, RFC 3161) binds the
attestation to a point in time certified by a THIRD party -- turning the
attestation from "signed at some unknown time" into "signed and timestamped by
TSA at 2026-09-30T12:00:00Z". That is the evidence-grade property a
human-sovereignty audit trail needs.

DESIGN -- honest, fail-closed, opt-in, dependency-declared
---------------------------------------------------------
  * The timestamp request (``TimeStampReq``) is built via the single DER
    authority ``src.common.asn1_der`` (pyasn1). The attestation
    payload bytes (the same bytes the RoT signature covers) are hashed
    (SHA-256) and sent to the TSA.
  * The TSA crypto operation (minting + verifying the RFC 3161 token) is
    delegated to the system ``openssl ts`` engine -- the reference
    implementation. This is a DECLARED dependency: if ``openssl`` is absent,
    verification FAILS CLOSED (never silently accepts). A real deployment may
    instead point ``tsa_url`` at an HTTP RFC 3161 authority; the request is
    identical, only transport changes.
  * Token parsing (extracting ``genTime`` and pulling the token out of a
    ``TimeStampResp``) is done by the same DER authority (RFC 3161/5652
    schema + canonical-DER gate) -- no fragile text scraping of
    ``openssl`` output.
  * Verification dispatches the cryptographic check to ``openssl ts -verify``;
    we never claim "timestamped" unless that command returns 0.

This module is storage-agnostic and independently testable. The live HC-01
integration decides *when* to call it (after HC-01 stabilises); this code just
provides the capability.

ENVIRONMENT (opt-in, all optional)
  JARVIS_AUDIT_TSA_CERT  path to TSA cert PEM (pinned, used to verify tokens)
  JARVIS_AUDIT_TSA_URL   optional HTTP RFC 3161 endpoint (production)
"""
from __future__ import annotations

import base64
from dataclasses import dataclass
import datetime as _dt
import hashlib
import os
import subprocess
import tempfile
from typing import List, Optional, Tuple

# --------------------------------------------------------------------------- #
# DER 编解码唯一权威：src.common.asn1_der（pyasn1，全球扩展第二十六批
# 分片 A）。旧手写 DER 编码器/解析器已删：伪 OID 照编、负整数崩、
# 不定长/尾随垃圾照收、截断裸 IndexError。以下 der_* 仅为既有调用面
# 的薄别名，全部委托单出口 fail-closed。
# --------------------------------------------------------------------------- #
from src.common.asn1_der import (
    encode_boolean as der_boolean,
    encode_generalized_time,
    encode_integer as der_integer,
    encode_null as der_null,
    encode_octet_string as der_octet_string,
    encode_oid as der_oid,
    encode_sequence as der_sequence,
)
from src.common.asn1_der import (
    extract_gen_time,
    extract_token_from_response,
)
from src.common.anchor_value import (
    bytes_or_none,
    count_or_none,
    index_or_none,
    record_or_none,
    signature_text_or_none,
    token_text_or_none,
)
from src.common.atomic_write import atomic_write_bytes, atomic_write_text, read_bounded_bytes
from src.common.base64_codec import b64_decode
from src.common.policy_value import HTTP_SCHEMES

der_generalized_time = encode_generalized_time  # der_* 薄别名面（__all_der__）

#: SHA-256 OBJECT IDENTIFIER (2.16.840.1.101.3.4.2.1).
_OID_SHA256 = "2.16.840.1.101.3.4.2.1"


__all_der__ = [
    "der_boolean",
    "der_generalized_time",
    "der_integer",
    "der_null",
    "der_octet_string",
    "der_oid",
    "der_sequence",
    "extract_gen_time",
    "extract_token_from_response",
]


def build_timestamp_query(data: bytes, nonce: int) -> bytes:
    """Build an RFC 3161 TimeStampReq (version 1) over SHA-256(data)."""
    judged = bytes_or_none(data, 64 * 1024 * 1024)
    judged_nonce = index_or_none(nonce, (1 << 63) - 1)
    if judged is None or judged_nonce is None:
        raise ValueError("timestamp query data/nonce shape is invalid")
    data, nonce = judged, judged_nonce
    digest = hashlib.sha256(data).digest()
    algorithm = der_sequence(der_oid(_OID_SHA256), der_null())
    message_imprint = der_sequence(algorithm, der_octet_string(digest))
    # SEQUENCE { version INTEGER 1, messageImprint, nonce INTEGER, certReq TRUE }
    return der_sequence(
        der_integer(1),
        message_imprint,
        der_integer(nonce),
        der_boolean(True),
    )


# --------------------------------------------------------------------------- #
# TSA engine -- openssl ts (reference implementation), fail-closed
# --------------------------------------------------------------------------- #
_OPENSSL_TIMEOUT_SECONDS = 30.0


def _openssl() -> str:
    exe = shutil_which("openssl")
    if exe is None:
        raise RuntimeError(
            "openssl not found on PATH; RFC 3161 timestamping requires the "
            "system openssl 'ts' engine (or set JARVIS_AUDIT_TSA_URL)"
        )
    return exe


def shutil_which(name: str) -> Optional[str]:
    import shutil

    return shutil.which(name)


def _mint_via_openssl(
    query_der: bytes,
    signer_cert_pem: bytes,
    signer_key_pem: bytes,
    chain_cert_pem: bytes,
) -> bytes:
    for blob in (query_der, signer_cert_pem, signer_key_pem,
                 chain_cert_pem):
        if bytes_or_none(blob, 1024 * 1024) is None:
            raise ValueError("timestamp minting input shape is invalid")
    exe = _openssl()
    with tempfile.TemporaryDirectory() as d:
        import pathlib

        q = pathlib.Path(d) / "query.der"
        tok = pathlib.Path(d) / "token.der"
        cert = pathlib.Path(d) / "signer.pem"
        key = pathlib.Path(d) / "signer.key"
        chain = pathlib.Path(d) / "chain.pem"
        atomic_write_bytes(q, query_der)
        atomic_write_bytes(cert, signer_cert_pem)
        atomic_write_bytes(key, signer_key_pem)
        atomic_write_bytes(chain, chain_cert_pem)
        r = subprocess.run(
            [
                exe,
                "ts",
                "-reply",
                "-queryfile",
                str(q),
                "-signer",
                str(cert),
                "-inkey",
                str(key),
                "-chain",
                str(chain),
                "-out",
                str(tok),
                "-token_out",
            ],
            capture_output=True,
            timeout=_OPENSSL_TIMEOUT_SECONDS,
        )
        if r.returncode != 0:
            raise RuntimeError(
                "openssl ts -reply failed: "
                + (r.stderr.decode("utf-8", "replace") or r.stdout.decode("utf-8", "replace"))
            )
        return read_bounded_bytes(tok, 16 * 1024 * 1024)


def _verify_via_openssl(
    token_der: bytes,
    data: bytes,
    ca_cert_pem: bytes,
    untrusted_cert_pem: Optional[bytes] = None,
) -> Tuple[bool, str]:
    for blob in (token_der, data, ca_cert_pem):
        if bytes_or_none(blob, 64 * 1024 * 1024) is None:
            return False, "timestamp verification input shape is invalid"
    if untrusted_cert_pem is not None and bytes_or_none(
            untrusted_cert_pem, 1024 * 1024) is None:
        return False, "timestamp verification input shape is invalid"
    try:
        exe = _openssl()
    except RuntimeError:
        return False, "openssl ts engine is unavailable"
    with tempfile.TemporaryDirectory() as d:
        import pathlib

        tok = pathlib.Path(d) / "token.der"
        dataf = pathlib.Path(d) / "data.bin"
        ca = pathlib.Path(d) / "ca.pem"
        atomic_write_bytes(tok, token_der)
        atomic_write_bytes(dataf, data)
        atomic_write_bytes(ca, ca_cert_pem)
        cmd = [
            exe,
            "ts",
            "-verify",
            "-token_in",
            "-in",
            str(tok),
            "-data",
            str(dataf),
            "-CAfile",
            str(ca),
            "-partial_chain",
        ]
        if untrusted_cert_pem is not None and untrusted_cert_pem != ca_cert_pem:
            untrusted = pathlib.Path(d) / "untrusted.pem"
            atomic_write_bytes(untrusted, untrusted_cert_pem)
            cmd += ["-untrusted", str(untrusted)]
        try:
            r = subprocess.run(
                cmd, capture_output=True, timeout=_OPENSSL_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            return False, "openssl ts -verify timed out"
        reason = (r.stderr or r.stdout).decode("utf-8", "replace").strip()
        return r.returncode == 0, reason


class TimestampToken:
    """A verified-or-pending RFC 3161 token plus provenance we persist."""

    __slots__ = ("token_der", "gen_time", "tsa_cert_id", "token_b64")

    def __init__(
        self,
        token_der: bytes,
        gen_time: Optional[_dt.datetime],
        tsa_cert_id: str,
    ):
        der = bytes_or_none(token_der)
        cert_id = token_text_or_none(tsa_cert_id, 256)
        if der is None or cert_id is None or not (
                gen_time is None
                or isinstance(gen_time, _dt.datetime)):
            raise ValueError("timestamp token shape is invalid")
        self.token_der = der
        self.gen_time = gen_time
        self.tsa_cert_id = cert_id
        self.token_b64 = base64.b64encode(der).decode("ascii")

    def to_record(self) -> dict:
        # Re-judge: slots are mutable after construction.
        judged = TimestampToken(self.token_der, self.gen_time,
                                self.tsa_cert_id)
        return {
            "tsa_token": judged.token_b64,
            "tsa_gen_time": judged.gen_time.isoformat()
            if judged.gen_time else None,
            "tsa_cert_id": judged.tsa_cert_id,
        }


@dataclass
class TimestampTokenBundle:
    """A quorum set of RFC 3161 tokens from independent TSAs (U53 HA).

    Trust in the timestamp is no longer pinned to a SINGLE TSA (a SPOF): a token
    is accepted only if at least ``threshold`` DISTINCT, independently operated
    TSAs attest the same payload. This removes the "one TSA outage (or
    compromise) breaks timestamping" liability of the single-TSA path.
    """

    threshold: int
    members: int
    tokens: List[dict]  # each is a TimestampToken.to_record() dict

    def _judged_tokens(self):
        """Cleaned token records, else None (never crash on garbage)."""
        if count_or_none(self.threshold) is None \
                or count_or_none(self.members) is None \
                or self.threshold > self.members:
            return None
        if not isinstance(self.tokens, (list, tuple)) \
                or len(self.tokens) > 1024:
            return None
        out = []
        seen = set()
        for rec in self.tokens:
            judged = record_or_none(
                rec, {"tsa_token", "tsa_gen_time", "tsa_cert_id"})
            if judged is None:
                return None
            # A TSA token is canonical base64 DER, judged by encoding
            # shape (signature authority), not the generic secret
            # scan random b64 trips ~1/500 (ci39 quorum flake).
            token = signature_text_or_none(judged["tsa_token"], 2_000_000)
            cert_id = token_text_or_none(judged["tsa_cert_id"], 256)
            gen_time = judged["tsa_gen_time"]
            if token is None or cert_id is None or cert_id in seen:
                return None
            if gen_time is not None:
                if token_text_or_none(gen_time, 64) is None:
                    return None
                try:
                    _dt.datetime.fromisoformat(gen_time)
                except ValueError:
                    return None
            try:
                if bytes_or_none(b64_decode(token)) is None:
                    return None
            except Exception:
                return None
            seen.add(cert_id)
            out.append({"tsa_token": token, "tsa_gen_time": gen_time,
                        "tsa_cert_id": cert_id})
        return out

    @property
    def token_b64(self) -> Optional[str]:
        tokens = self._judged_tokens()
        return tokens[0]["tsa_token"] if tokens else None

    @property
    def tsa_cert_id(self) -> Optional[str]:
        tokens = self._judged_tokens()
        return tokens[0]["tsa_cert_id"] if tokens else None

    @property
    def gen_time(self) -> Optional["_dt.datetime"]:
        tokens = self._judged_tokens()
        if not tokens or not tokens[0]["tsa_gen_time"]:
            return None
        return _dt.datetime.fromisoformat(tokens[0]["tsa_gen_time"])

    def to_record(self) -> dict:
        tokens = self._judged_tokens()
        if tokens is None:
            raise ValueError("timestamp token bundle shape is invalid")
        return {
            "threshold": self.threshold,
            "members": self.members,
            "tokens": tokens,
        }

    @classmethod
    def from_record(cls, d: dict) -> "TimestampTokenBundle":
        rec = record_or_none(d, {"threshold", "members", "tokens"})
        if rec is None:
            raise ValueError("timestamp token bundle record is invalid")
        bundle = cls(threshold=rec["threshold"], members=rec["members"],
                     tokens=rec["tokens"])
        judged = bundle.to_record()
        return cls(
            threshold=judged["threshold"], members=judged["members"], tokens=judged["tokens"]
        )


class QuorumTimestampAuthority:
    """A TSA that requires K-of-M independent TSAs to agree (high availability).

    Wraps a list of :class:`TrustedTimestampAuthority` members. ``request_token``
    mints from every reachable member (a member outage is tolerated as long as
    ``quorum`` members still succeed); ``verify_bundle`` accepts only if at least
    ``quorum`` DISTINCT members verify their token against the SAME payload.
    Fail-closed: a token from a TSA not in the member set is ignored; a tampered
    payload fails every member; falling below quorum rejects.
    """

    def __init__(self, members: List["TrustedTimestampAuthority"], quorum: int):
        if not isinstance(members, (list, tuple)) or not members \
                or len(members) > 1024:
            raise ValueError("QuorumTimestampAuthority needs TSA members")
        judged_quorum = count_or_none(quorum, len(members))
        cert_ids = []
        for member in members:
            cert_id = token_text_or_none(
                getattr(member, "cert_id", None), 256)
            if cert_id is None or not callable(
                    getattr(member, "verify_token", None)) or not callable(
                    getattr(member, "request_token", None)):
                raise ValueError("quorum member shape is invalid")
            cert_ids.append(cert_id)
        if judged_quorum is None or len(set(cert_ids)) != len(cert_ids):
            raise ValueError("quorum threshold/members shape is invalid")
        self._members = list(members)
        self._quorum = judged_quorum

    def request_token(
        self, data: bytes, *, require_full: bool = False
    ) -> TimestampTokenBundle:
        """Mint from each reachable member; require >= quorum successes."""
        if bytes_or_none(data, 64 * 1024 * 1024) is None \
                or not isinstance(require_full, bool):
            raise ValueError("quorum request shape is invalid")
        collected: List[dict] = []
        errors: List[str] = []
        for m in self._members:
            try:
                tok = m.request_token(data)
                record = tok.to_record()
                if record.get("tsa_cert_id") != m.cert_id:
                    raise ValueError("member token cert mismatch")
                collected.append(record)
            except Exception as exc:  # noqa: BLE001
                errors.append(type(exc).__name__)
        if require_full and len(collected) != len(self._members):
            raise RuntimeError(
                "quorum request: %d/%d TSAs succeeded; require_full=True: %r"
                % (len(collected), len(self._members), errors)
            )
        if len(collected) < self._quorum:
            raise RuntimeError(
                "quorum request: only %d/%d TSAs succeeded, below threshold %d: %r"
                % (len(collected), len(self._members), self._quorum, errors)
            )
        return TimestampTokenBundle(
            threshold=self._quorum, members=len(self._members), tokens=collected
        )

    def verify_bundle(
        self, bundle: TimestampTokenBundle, data: bytes
    ) -> Tuple[bool, str]:
        """Fail-closed quorum verification: >= threshold DISTINCT members.

        The authority's own quorum is the bar: a stored bundle cannot
        lower it (threshold=0 previously verified with zero members).
        """
        if not isinstance(bundle, TimestampTokenBundle):
            return False, "not a TimestampTokenBundle"
        if bytes_or_none(data, 64 * 1024 * 1024) is None:
            return False, "timestamp payload shape is invalid"
        try:
            rec = bundle.to_record()
        except (ValueError, AttributeError):
            return False, "timestamp token bundle shape is invalid"
        if rec["threshold"] != self._quorum \
                or rec["members"] != len(self._members):
            return False, "bundle quorum does not match this authority"
        if len(rec["tokens"]) < self._quorum:
            return False, "bundle holds %d tokens, threshold %d" % (
                len(rec["tokens"]), self._quorum)
        ok_count = 0
        seen_certs: set = set()
        for token_rec in rec["tokens"]:
            cid = token_rec["tsa_cert_id"]
            member = self._member_by_cert_id(cid)
            if member is None or cid in seen_certs:
                continue
            try:
                tok = TimestampToken(
                    token_der=b64_decode(token_rec["tsa_token"]),
                    gen_time=None,
                    tsa_cert_id=cid,
                )
                ok, _reason = member.verify_token(tok, data)
            except Exception:
                ok = False
            if ok is True:
                ok_count += 1
                seen_certs.add(cid)
        if ok_count >= self._quorum:
            return True, "ok (%d/%d members verified)" % (
                ok_count, len(self._members))
        return False, "only %d/%d members verified, threshold %d" % (
            ok_count, len(self._members), self._quorum)

    def _member_by_cert_id(self, cid) -> Optional["TrustedTimestampAuthority"]:
        for m in self._members:
            if m.cert_id == cid:
                return m
        return None


class TrustedTimestampAuthority:
    """Obtain + verify RFC 3161 trusted timestamps for attestation payloads.

    ``tsa_cert_pem`` is the PINNED TSA certificate used to verify tokens
    (fail-closed: a token signed by any other cert is rejected). If ``tsa_url``
    is set, tokens are fetched over HTTP from that RFC 3161 endpoint; otherwise
    a local ``openssl ts`` signer (``signer_cert_pem``/``signer_key_pem``) mints
    them -- used for self-contained testing and air-gapped operation.
    """

    def __init__(
        self,
        tsa_cert_pem: bytes,
        tsa_url: Optional[str] = None,
        signer_cert_pem: Optional[bytes] = None,
        signer_key_pem: Optional[bytes] = None,
    ):
        ca = bytes_or_none(tsa_cert_pem, 1024 * 1024)
        signer_cert = bytes_or_none(signer_cert_pem, 1024 * 1024) \
            if signer_cert_pem is not None else ca
        signer_key = bytes_or_none(signer_key_pem, 1024 * 1024) \
            if signer_key_pem is not None else None
        if ca is None or signer_cert is None or (
                signer_key_pem is not None and signer_key is None):
            raise ValueError("TSA certificate/key shape is invalid")
        if tsa_url is not None:
            from urllib.parse import urlsplit
            if token_text_or_none(tsa_url, 2048) is None:
                raise ValueError("TSA URL shape is invalid")
            parts = urlsplit(tsa_url)
            if parts.scheme not in HTTP_SCHEMES \
                    or not parts.hostname or parts.username \
                    or parts.password:
                raise ValueError("TSA URL shape is invalid")
        self._ca = ca
        self._url = tsa_url
        self._signer_cert = signer_cert
        self._signer_key = signer_key
        self._cert_id = hashlib.sha256(ca).hexdigest()[:32]

    @property
    def cert_id(self) -> str:
        """Public pin of the TSA cert (used by QuorumTimestampAuthority)."""
        return self._cert_id

    @classmethod
    def from_env(cls) -> Optional["TrustedTimestampAuthority"]:
        cert_path = os.environ.get("JARVIS_AUDIT_TSA_CERT")
        if not cert_path:
            return None
        if not os.path.exists(cert_path):
            raise FileNotFoundError(
                "JARVIS_AUDIT_TSA_CERT points to a missing cert: %s" % cert_path
            )
        with open(cert_path, "rb") as fh:
            cert = fh.read(1024 * 1024 + 1)
        if len(cert) > 1024 * 1024:
            raise ValueError(
                "JARVIS_AUDIT_TSA_CERT cert file exceeds 1 MiB: %s"
                % cert_path)
        url = os.environ.get("JARVIS_AUDIT_TSA_URL")
        return cls(tsa_cert_pem=cert, tsa_url=url)

    def request_token(self, data: bytes) -> TimestampToken:
        """Obtain an RFC 3161 token binding the SHA-256 of ``data`` to a time."""
        if bytes_or_none(data, 64 * 1024 * 1024) is None:
            raise ValueError("timestamp payload shape is invalid")
        import secrets

        query = build_timestamp_query(data, nonce=secrets.randbits(63))
        if self._url:
            token_der = self._fetch_http(query)
        else:
            if self._signer_key is None:
                raise RuntimeError(
                    "no TSA URL and no local signer key configured; cannot mint token"
                )
            token_der = _mint_via_openssl(
                query, self._signer_cert, self._signer_key, self._ca
            )
        gen_time = extract_gen_time(token_der)
        return TimestampToken(token_der, gen_time, self._cert_id)

    def _fetch_http(self, query_der: bytes) -> bytes:
        import urllib.request

        req = urllib.request.Request(
            self._url,
            data=query_der,
            headers={
                "Content-Type": "application/timestamp-query",
                "Accept": "application/timestamp-reply",
            },
        )
        with urllib.request.urlopen(req, timeout=15) as resp:  # nosec B310
            body = resp.read(1024 * 1024 + 1)
            if len(body) > 1024 * 1024:
                raise RuntimeError("TSA response exceeds size bounds")
        token = extract_token_from_response(body)
        if token is None:
            # Some TSAs return the bare token directly.
            token = body
        return token

    def verify_token(self, token: TimestampToken, data: bytes) -> Tuple[bool, str]:
        """Verify a token cryptographically against the pinned TSA cert.

        Fail-closed: returns (False, reason) on ANY failure -- bad signature,
        hash mismatch, wrong/untrusted TSA cert, or missing openssl. Never
        returns (True, ...) unless ``openssl ts -verify`` returns 0.
        """
        if not isinstance(token, TimestampToken) \
                or bytes_or_none(data, 64 * 1024 * 1024) is None:
            return False, "timestamp token/payload shape is invalid"
        try:
            token.to_record()
        except (ValueError, AttributeError):
            return False, "timestamp token shape is invalid"
        ok, reason = _verify_via_openssl(token.token_der, data, self._ca, self._signer_cert)
        if not ok:
            return False, reason or "openssl ts -verify failed"
        if token.tsa_cert_id != self._cert_id:
            return False, "token cert_id does not match pinned TSA cert"
        return True, "ok"


# --------------------------------------------------------------------------- #
# Test / air-gap helper: generate a CA + TSA-leaf keypair (EKU timeStamping)
# --------------------------------------------------------------------------- #
def generate_test_tsa_keypair(key_size: int = 2048) -> Tuple[bytes, bytes, bytes]:
    """Create a TEST timestamp authority: (tsa_key, tsa_leaf_cert, ca_cert).

    RFC 3161 requires the signer cert to be issued by a CA -- a self-signed TSA
    cert fails ``openssl ts``'s purpose check. This mirrors a REAL TSA: a CA
    root plus a leaf cert with ExtendedKeyUsage=timeStamping. The leaf is the
    signer; the CA is the pinned, trusted verification anchor.

    Intended for LOCAL testing and air-gapped operation only. Production must
    use a real, independently operated TSA whose cert is pinned via
    JARVIS_AUDIT_TSA_CERT.
    """
    if key_size not in (2048, 3072, 4096) \
            or isinstance(key_size, bool):
        raise ValueError("test TSA key size is invalid")
    exe = _openssl()
    with tempfile.TemporaryDirectory() as d:
        import pathlib

        p = pathlib.Path(d)
        ca_key = p / "ca.key"
        ca_crt = p / "ca.crt"
        tsa_key = p / "tsa.key"
        tsa_csr = p / "tsa.csr"
        tsa_crt = p / "tsa.crt"
        extfile = p / "tsa.ext"
        atomic_write_text(
            extfile,
            "basicConstraints=critical,CA:FALSE\n"
            "keyUsage=critical,digitalSignature\n"
            "extendedKeyUsage=critical,timeStamping\n",
            encoding="utf-8",
        )
        # 1. CA root.
        r = subprocess.run(
            [
                exe, "req", "-x509", "-newkey", "rsa:%d" % key_size,
                "-keyout", str(ca_key), "-out", str(ca_crt), "-days", "3650",
                "-nodes", "-subj", "/CN=JARVIS-Test-TSA-CA",
                "-addext", "basicConstraints=critical,CA:TRUE",
                "-addext", "keyUsage=critical,keyCertSign,cRLSign",
            ],
            capture_output=True,
            timeout=_OPENSSL_TIMEOUT_SECONDS,
        )
        if r.returncode != 0:
            raise RuntimeError(
                "openssl req (test CA) failed: "
                + (r.stderr.decode("utf-8", "replace") or r.stdout.decode("utf-8", "replace"))
            )
        # 2. TSA leaf key + CSR.
        r = subprocess.run(
            [
                exe, "req", "-newkey", "rsa:%d" % key_size,
                "-keyout", str(tsa_key), "-out", str(tsa_csr), "-nodes",
                "-subj", "/CN=JARVIS-Test-TSA",
            ],
            capture_output=True,
            timeout=_OPENSSL_TIMEOUT_SECONDS,
        )
        if r.returncode != 0:
            raise RuntimeError(
                "openssl req (test TSA CSR) failed: "
                + (r.stderr.decode("utf-8", "replace") or r.stdout.decode("utf-8", "replace"))
            )
        # 3. Sign the leaf with the CA (EKU timeStamping).
        r = subprocess.run(
            [
                exe, "x509", "-req", "-in", str(tsa_csr), "-CA", str(ca_crt),
                "-CAkey", str(ca_key), "-CAcreateserial", "-out", str(tsa_crt),
                "-days", "3650", "-extfile", str(extfile),
            ],
            capture_output=True,
            timeout=_OPENSSL_TIMEOUT_SECONDS,
        )
        if r.returncode != 0:
            raise RuntimeError(
                "openssl x509 (test TSA leaf) failed: "
                + (r.stderr.decode("utf-8", "replace") or r.stdout.decode("utf-8", "replace"))
            )
        return (read_bounded_bytes(tsa_key, 1024 * 1024),
                read_bounded_bytes(tsa_crt, 1024 * 1024),
                read_bounded_bytes(ca_crt, 1024 * 1024))
