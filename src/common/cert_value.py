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

import ipaddress
import os
import re
import ssl
import stat
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

MAX_CERT_BYTES = 1024 * 1024
MAX_KEY_BYTES = 256 * 1024
MAX_BODY_BYTES = 128 * 1024 * 1024
MAX_PATH = 8192
MAX_HEADERS = 100
MAX_HEADER_VALUE = 8192

_DIGITS_RE = re.compile(r"^[0-9]{1,10}$")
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
    if type(raw) is not str or not _DIGITS_RE.match(raw):
        return None
    value = int(raw)
    return value if 1 <= value <= 65535 else None


def _judged_ip(raw: Any) -> Optional[ipaddress._BaseAddress]:
    if type(raw) is not str or not raw or len(raw) > 64:
        return None
    value = raw[1:-1] if raw.startswith("[") and raw.endswith("]") else raw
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
    if parsed.is_loopback or parsed.is_private or parsed.is_link_local:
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
    return raw


def judged_content_length(raw: Any) -> Optional[int]:
    """Exact bounded Content-Length; absent reads 0."""
    if raw is None:
        return 0
    if type(raw) is not str or not _DIGITS_RE.match(raw):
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
        if not name or len(name) > 128 or len(value) > MAX_HEADER_VALUE:
            continue
        if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in name + value):
            continue
        if name.lower() == "connection":
            named.update(
                part.strip().lower() for part in value.split(",") if part.strip())
        rows.append((name, value))
    return [(n, v) for n, v in rows
            if n.lower() not in _HOP_BY_HOP and n.lower() not in named]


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
        cert_bytes = cert_path.read_bytes()
        key_bytes = key_path.read_bytes()
    except OSError:
        return "missing_or_invalid_file"
    blocks = _PEM_BLOCK_RE.findall(cert_bytes)
    if not blocks or any(kind != b"CERTIFICATE" for kind in blocks):
        return "invalid_certificate"
    if len(blocks) > 16:
        return "invalid_certificate"
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import serialization
    except Exception:  # noqa: BLE001 - missing dep fails closed
        return "crypto_unavailable"
    moment = now if type(now) is datetime else datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    leaf = None
    for match in _PEM_BLOCK_RE.finditer(cert_bytes):
        try:
            parsed = x509.load_pem_x509_certificate(match.group(0))
        except Exception:  # noqa: BLE001
            return "invalid_certificate"
        if leaf is None:
            leaf = parsed
        if moment < parsed.not_valid_before_utc:
            return "not_yet_valid"
        if moment > parsed.not_valid_after_utc:
            return "expired"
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
        ctx = ssl.create_default_context(cafile=str(cert_path))
    except (OSError, ssl.SSLError):
        return None
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx
