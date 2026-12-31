"""TLS cert/proxy shape judging sole authority (cert-check 2026-12-27).

The local HTTPS proxy trusted its inputs as-is: it served an expired
certificate and a world-readable private key without a word, crashed
with tracebacks on garbage/out-of-range ports, a directory cert and
a cert/key mismatch, forwarded to an arbitrary public backend host
taken from the environment, and built the backend URL by string
concatenation so a request path of ``@evil.example.com/x`` retargeted
the proxy -- with the caller's Authorization header -- to that host.
Content-Length garbage crashed the handler and negative/huge lengths
read unbounded into memory.  The launcher probed HTTPS readiness
with ``CERT_NONE``, so any TLS server presenting any certificate
read as "ready".  Everything here is exact-type, bounded and
fail-closed; reasons are neutral codes, never echoed input.
"""
from __future__ import annotations

from src.common.policy_value import DOT_SEGMENTS

import ipaddress
import os
import re
import ssl
import stat
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from .atomic_write import read_bounded_bytes

MAX_CERT_BYTES = 1024 * 1024
MAX_KEY_BYTES = 256 * 1024
MAX_BODY_BYTES = 128 * 1024 * 1024
MAX_PATH = 8192
MAX_HEADERS = 100
MAX_HEADER_VALUE = 8192

_DIGITS_RE = re.compile(r"0|[1-9][0-9]{0,9}")
_HEADER_NAME_RE = re.compile(r"[!#$%&'*+\-.^_`|~0-9A-Za-z]{1,128}")
_BACKEND_NETS = tuple(ipaddress.ip_network(n) for n in (
    "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
    "169.254.0.0/16", "::1/128", "fc00::/7", "fe80::/10"))
_MAX_VALIDITY = timedelta(days=3662)
_WEAK_HASHES = frozenset({"md5", "sha1"})
_STRONG_CURVES = frozenset({"secp256r1", "secp384r1", "secp521r1"})
_PEM_BLOCK_RE = re.compile(
    rb"-----BEGIN ([A-Z0-9 ]+)-----.*?-----END \1-----", re.DOTALL)
_HOP_BY_HOP = frozenset({
    "host", "connection", "content-length", "transfer-encoding",
    "upgrade", "proxy-authorization", "proxy-connection", "te",
    "trailer", "keep-alive",
})
_WILDCARD = frozenset({"0.0.0.0", "::", "[::]"})


def judged_port(raw: Any, default: Any) -> Optional[int]:
    """Exact decimal port 1-65535; ``None`` raw takes the default."""
    if raw is None:
        raw = default
        if type(raw) is int:
            return raw if 1 <= raw <= 65535 else None
    if type(raw) is not str or not _DIGITS_RE.fullmatch(raw):
        return None
    value = int(raw)
    return value if 1 <= value <= 65535 else None


def _judged_ip(raw: Any) -> Optional[ipaddress._BaseAddress]:
    if type(raw) is not str or not raw or len(raw) > 64:
        return None
    value = raw[1:-1] if raw.startswith("[") and raw.endswith("]") else raw
    if "%" in value:  # zone ids are not connectable host spellings here
        return None
    try:
        return ipaddress.ip_address(value)
    except ValueError:
        return None


def judged_listen_host(raw: Any) -> Optional[str]:
    """Listen host: localhost or an IP literal (wildcard allowed)."""
    if type(raw) is str and raw.strip().lower() == "localhost":
        return "localhost"
    parsed = _judged_ip(raw)
    return str(parsed) if parsed is not None else None


def judged_backend_host(raw: Any) -> Optional[str]:
    """Backend host: loopback/private/link-local only, never public.

    The proxy exists to wrap the local console; a public backend
    turns it into an open relay carrying the caller's headers.
    Wildcard binds map to loopback for connecting.
    """
    if type(raw) is str and raw.strip() in _WILDCARD:
        return "127.0.0.1"
    if type(raw) is str and raw.strip().lower() == "localhost":
        return "localhost"
    parsed = _judged_ip(raw)
    if parsed is None:
        return None
    if parsed.is_unspecified:
        return "127.0.0.1"
    # is_private also covers TEST-NET/documentation/benchmark/
    # reserved space -- explicit local networks only (cert-check-b).
    mapped = getattr(parsed, "ipv4_mapped", None)
    if mapped is not None:
        parsed = mapped
    if any(parsed.version == net.version and parsed in net
           for net in _BACKEND_NETS):
        return str(parsed)
    return None


def judged_proxy_path(raw: Any) -> Optional[str]:
    """Origin-form request target only; never retargets the backend."""
    if type(raw) is not str or not raw or len(raw) > MAX_PATH:
        return None
    if not raw.startswith("/") or raw.startswith("//"):
        return None
    if any(ord(ch) <= 0x20 or ord(ch) == 0x7F or ch == "\\" for ch in raw):
        return None
    if "#" in raw:
        return None
    lowered = raw.lower()
    for encoded in ("%00", "%5c"):
        if encoded in lowered:
            return None
    if re.search(r"%(0[0-9a-f]|1[0-9a-f]|7f)", lowered):
        return None
    # Encoded separators are traversal spellings a decoding backend
    # reassembles (/%2e%2e%2fetc, /..%2fetc, double-encoded %252f):
    # reject encoded / and \ at any encoding depth, ;params dot
    # segments (/..;/etc) and dot-only segments (/....//etc).
    path_part = raw.split("?", 1)[0]
    probe = path_part.lower()
    for _ in range(3):
        if "%2f" in probe or "%5c" in probe:
            return None
        decoded_probe = probe.replace("%25", "%")
        if decoded_probe == probe:
            break
        probe = decoded_probe
    for segment in path_part.split("/"):
        decoded = segment.lower().replace("%2e", ".").replace("%252e", ".")
        head = decoded.split(";", 1)[0]
        if head in DOT_SEGMENTS or (len(head) > 2 and set(head) == {"."}):
            return None
    return raw


def judged_content_length(raw: Any) -> Optional[int]:
    """Exact bounded Content-Length; absent reads 0."""
    if raw is None:
        return 0
    if type(raw) is not str or not _DIGITS_RE.fullmatch(raw):
        return None
    value = int(raw)
    return value if value <= MAX_BODY_BYTES else None


def judged_forward_headers(items: Any) -> list:
    """Forwardable headers: hop-by-hop (incl. Connection-named) out."""
    if type(items) not in (list, tuple):
        return []
    named = set()
    rows = []
    for item in items[:MAX_HEADERS]:
        if type(item) not in (list, tuple) or len(item) != 2:
            continue
        name, value = item
        if type(name) is not str or type(value) is not str:
            continue
        if len(value) > MAX_HEADER_VALUE:
            continue
        if not _HEADER_NAME_RE.fullmatch(name):
            continue
        if value != value.strip():
            continue
        if any(ord(ch) < 0x20 or 0x7F <= ord(ch) <= 0x9F
               or unicodedata.category(ch) in ("Cf", "Co", "Cc")
               for ch in value):
            continue
        if name.lower() == "connection":
            named.update(
                part.strip().lower() for part in value.split(",") if part.strip())
        rows.append((name, value))
    kept = [(n, v) for n, v in rows
            if n.lower() not in _HOP_BY_HOP and n.lower() not in named]
    # Duplicate names with differing values are ambiguous (two
    # Authorization headers ride as one identity) -- drop both;
    # identical duplicates dedupe to one (cert-check-b).
    seen = {}
    ambiguous = set()
    for name, value in kept:
        key = name.lower()
        if key in seen and seen[key] != value:
            ambiguous.add(key)
        seen.setdefault(key, value)
    out = []
    emitted = set()
    for name, value in kept:
        key = name.lower()
        if key in ambiguous or key in emitted:
            continue
        emitted.add(key)
        out.append((name, value))
    return out


def _judged_file(raw: Any, limit: int) -> Optional[Path]:
    if type(raw) is not str or not raw or len(raw) > 4096:
        return None
    if "\x00" in raw or any(0xD800 <= ord(ch) <= 0xDFFF for ch in raw):
        return None
    path = Path(raw)
    try:
        info = path.stat()
    except OSError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_size > limit or info.st_size == 0:
        return None
    return path


def _pem_only(data: bytes, kinds: frozenset) -> Optional[list]:
    """PEM blocks of allowed kinds and nothing else but whitespace."""
    blocks = _PEM_BLOCK_RE.findall(data)
    if not blocks or any(kind not in kinds for kind in blocks):
        return None
    residue = _PEM_BLOCK_RE.sub(b"", data)
    if residue.strip():
        return None
    return [m.group(0) for m in _PEM_BLOCK_RE.finditer(data)]


def _public_key_strong(public_key: Any) -> bool:
    """RSA>=2048 / EC P-256+ / Ed25519+ only; DSA and weak curves out."""
    name = type(public_key).__name__
    if name == "RSAPublicKey":
        numbers = public_key.public_numbers()
        return public_key.key_size >= 2048 and numbers.e >= 3 \
            and numbers.e % 2 == 1
    if name in ("EllipticCurvePublicKey", "ECPublicKey"):
        return public_key.curve.name in _STRONG_CURVES
    return name in ("Ed25519PublicKey", "Ed448PublicKey")


def _parsed_certs(cert_bytes: bytes, now: Any):
    """(leaf, None) or (None, reason): clean PEM, validity window,
    bounded lifespan, strong key/signature, leaf not a CA."""
    pem_blocks = _pem_only(cert_bytes, frozenset({b"CERTIFICATE"}))
    if pem_blocks is None or len(pem_blocks) > 16:
        return None, "invalid_certificate"
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import serialization
    except Exception:  # noqa: BLE001
        return None, "crypto_unavailable"
    moment = now if type(now) is datetime else datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    leaf = None
    seen_der = set()
    for index, block in enumerate(pem_blocks):
        try:
            parsed = x509.load_pem_x509_certificate(block)
        except Exception:  # noqa: BLE001
            return None, "invalid_certificate"
        der = parsed.public_bytes(serialization.Encoding.DER)
        if der in seen_der:
            return None, "duplicate_certificate"
        seen_der.add(der)
        if leaf is None:
            leaf = parsed
        else:
            # Extra chain certs must be CA certs; an unrelated leaf
            # riding the chain is not a chain (certificate-check).
            try:
                chain_bc = parsed.extensions.get_extension_for_class(
                    x509.BasicConstraints).value
            except Exception:  # noqa: BLE001
                return None, "invalid_chain"
            if not chain_bc.ca:
                return None, "invalid_chain"
        if moment < parsed.not_valid_before_utc:
            return None, "not_yet_valid"
        if moment > parsed.not_valid_after_utc:
            return None, "expired"
        if parsed.not_valid_after_utc - parsed.not_valid_before_utc \
                > _MAX_VALIDITY:
            return None, "validity_too_long"
        hash_alg = parsed.signature_hash_algorithm
        if hash_alg is not None and hash_alg.name.lower() in _WEAK_HASHES:
            return None, "weak_signature"
        if not _public_key_strong(parsed.public_key()):
            return None, "weak_key"
    try:
        constraints = leaf.extensions.get_extension_for_class(
            x509.BasicConstraints).value
        if constraints.ca:
            return None, "leaf_is_ca"
    except x509.ExtensionNotFound:
        pass
    except Exception:  # noqa: BLE001
        return None, "invalid_certificate"
    # Leaf purpose: SAN required (CN-only is refused by browsers),
    # EKU when present must allow serverAuth, KeyUsage when present
    # must allow a TLS handshake signature/key exchange.
    try:
        san = leaf.extensions.get_extension_for_class(
            x509.SubjectAlternativeName).value
        if not (san.get_values_for_type(x509.DNSName)
                or san.get_values_for_type(x509.IPAddress)):
            return None, "missing_san"
    except x509.ExtensionNotFound:
        return None, "missing_san"
    except Exception:  # noqa: BLE001
        return None, "invalid_certificate"
    try:
        eku = leaf.extensions.get_extension_for_class(
            x509.ExtendedKeyUsage).value
        if x509.OID_SERVER_AUTH not in list(eku):
            return None, "wrong_eku"
    except x509.ExtensionNotFound:
        pass
    except Exception:  # noqa: BLE001
        return None, "invalid_certificate"
    try:
        ku = leaf.extensions.get_extension_for_class(x509.KeyUsage).value
        if not (ku.digital_signature or ku.key_encipherment
                or ku.key_agreement):
            return None, "wrong_key_usage"
    except x509.ExtensionNotFound:
        pass
    except Exception:  # noqa: BLE001
        return None, "invalid_certificate"
    return leaf, None


def tls_pair_reason(cert: Any, key: Any, now: Any = None) -> Optional[str]:
    """Neutral reason code the pair is unusable, or ``None`` if sound.

    Checks shape, same-file, POSIX key permissions, PEM block kinds
    (no private key riding in the cert file), leaf+chain validity
    window, and that the key actually matches the leaf certificate.
    """
    cert_path = _judged_file(cert, MAX_CERT_BYTES)
    key_path = _judged_file(key, MAX_KEY_BYTES)
    if cert_path is None or key_path is None:
        return "missing_or_invalid_file"
    try:
        if os.path.samefile(cert_path, key_path):
            return "cert_equals_key"
    except OSError:
        return "missing_or_invalid_file"
    if os.name == "posix":
        try:
            mode = stat.S_IMODE(key_path.stat().st_mode)
        except OSError:
            return "missing_or_invalid_file"
        if mode & 0o077:
            return "key_permissions"
    try:
        cert_bytes = read_bounded_bytes(cert_path, MAX_CERT_BYTES)
        key_bytes = read_bounded_bytes(key_path, MAX_CERT_BYTES)
    except OSError:
        return "missing_or_invalid_file"
    leaf, reason = _parsed_certs(cert_bytes, now)
    if reason is not None:
        return reason
    if _pem_only(key_bytes, frozenset({
            b"PRIVATE KEY", b"RSA PRIVATE KEY", b"EC PRIVATE KEY"})) is None:
        return "invalid_key"
    try:
        from cryptography.hazmat.primitives import serialization
    except Exception:  # noqa: BLE001 - missing dep fails closed
        return "crypto_unavailable"
    try:
        private = serialization.load_pem_private_key(key_bytes, password=None)
    except Exception:  # noqa: BLE001 - encrypted/garbage key
        return "invalid_key"
    try:
        leaf_spki = leaf.public_key().public_bytes(
            serialization.Encoding.DER,
            serialization.PublicFormat.SubjectPublicKeyInfo)
        key_spki = private.public_key().public_bytes(
            serialization.Encoding.DER,
            serialization.PublicFormat.SubjectPublicKeyInfo)
    except Exception:  # noqa: BLE001
        return "invalid_key"
    if leaf_spki != key_spki:
        return "key_mismatch"
    return None


def judged_tls_pair(cert: Any, key: Any, now: Any = None) -> Optional[tuple]:
    """``(cert, key)`` paths when the pair is sound, else ``None``."""
    if tls_pair_reason(cert, key, now) is not None:
        return None
    return (cert, key)


def judged_tls_client_context(cert: Any) -> Optional[ssl.SSLContext]:
    """Client context pinned to this self-signed cert as trust anchor.

    Hostname checking stays off (the SAN may name a LAN address the
    probe does not use), but the chain must verify against exactly
    the configured certificate -- any other cert is not "ready".
    """
    cert_path = _judged_file(cert, MAX_CERT_BYTES)
    if cert_path is None:
        return None
    try:
        cert_bytes = read_bounded_bytes(cert_path, MAX_CERT_BYTES)
    except OSError:
        return None
    # An expired/weak/CA leaf must not read as a ready pin: OpenSSL
    # may ignore trust-anchor expiry (cert-check-b).
    _leaf, reason = _parsed_certs(cert_bytes, None)
    if reason is not None:
        return None
    try:
        ctx = ssl.create_default_context(cafile=str(cert_path))
    except (OSError, ssl.SSLError):
        return None
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx


def judged_ca_context(ca_file: Any) -> Optional[ssl.SSLContext]:
    """Client context trusting a judged CA bundle, else ``None``.

    ``SSL_CERT_FILE`` garbage/directory/missing must fail closed
    with a neutral refusal, never an uncaught traceback and never
    a silent fall-back to system trust (cert-check-b).
    """
    ca_path = _judged_file(ca_file, MAX_CERT_BYTES * 4)
    if ca_path is None:
        return None
    try:
        data = read_bounded_bytes(ca_path, MAX_CERT_BYTES * 4)
    except OSError:
        return None
    blocks = _pem_only(data, frozenset({b"CERTIFICATE"}))
    if blocks is None or len(blocks) > 1024:
        return None
    # Parse and judge every anchor: an expired or weak-key cert in
    # the bundle must not silently become trust (OpenSSL ignores
    # trust-anchor expiry).  A self-signed leaf pin stays allowed;
    # root lifespans run decades, so the cap is 40 years, not the
    # leaf cap (certificate-check).
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import serialization
    except Exception:  # noqa: BLE001
        return None
    moment = datetime.now(timezone.utc)
    seen_der = set()
    for block in blocks:
        try:
            parsed = x509.load_pem_x509_certificate(block)
        except Exception:  # noqa: BLE001
            return None
        der = parsed.public_bytes(serialization.Encoding.DER)
        if der in seen_der:
            return None
        seen_der.add(der)
        if moment < parsed.not_valid_before_utc \
                or moment > parsed.not_valid_after_utc:
            return None
        # ci40: a self-signed trust anchor's own signature is
        # never verified, so sha1-signed / >40y system roots
        # (real CA bundles carry both) must not reject the
        # whole bundle; weak-hash/lifespan caps still judge
        # non-self-signed anchors.  Expired/weak-key/duplicate
        # anchors still reject the bundle.
        self_signed = parsed.subject == parsed.issuer
        if not self_signed and \
                parsed.not_valid_after_utc \
                - parsed.not_valid_before_utc \
                > timedelta(days=14610):
            return None
        hash_alg = parsed.signature_hash_algorithm
        if not self_signed and hash_alg is not None \
                and hash_alg.name.lower() in _WEAK_HASHES:
            return None
        if not _public_key_strong(parsed.public_key()):
            return None
    try:
        ctx = ssl.create_default_context(cafile=str(ca_path))
    except (OSError, ssl.SSLError):
        return None
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx
