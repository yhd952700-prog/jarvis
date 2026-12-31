"""Signing-tool shape judging sole authority (signing-check 2026-12-27).

The residual signing surfaces trusted their inputs as-is: the release
manifest signer accepted an explicit ``sequence`` lower than (or equal
to) the existing one and duplicate JSON keys resetting it, defeating
the anti-replay watermark it exists to maintain; it signed artifacts
reached by ``../`` traversal or absolute paths outside the release
directory (which the client resolver then refuses); secret-shaped
extra fields rode into the signed manifest and were legitimised by
the manifest signature; ``export-public-key --out`` pointing at the
private key destroyed it; ``keygen --force`` over a world-readable
placeholder kept mode 0644 and ``force="false"`` overwrote anyway.
The local-cert generator accepted zero/huge/bool validity, wildcard
and public-internet SANs, ``cert == key`` (key overwrote cert), and a
symlinked key path overwriting its target, and issued a self-signed
cert with no BasicConstraints/KeyUsage/EKU at all.  Everything here
is exact-type, bounded and fail-closed.  Strict JSON delegates to
atomic_value; secret shapes delegate to redaction.
"""
from __future__ import annotations

import ipaddress
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from .atomic_value import strict_json_loads
from .redaction import contains_secret
from src.common.policy_value import exact_bool_or_none
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import ABSOLUTE_PATH_PREFIXES

MAX_MANIFEST_BYTES = 4 * 1024 * 1024
MAX_TEXT = 4096
MAX_CERT_DAYS = 3650
_MAX_NODES = 100_000
_MAX_DEPTH = 32

_SECRET_KEY_RE = re.compile(
    r"(?i)(api[_-]?key|secret|password|passwd|private[_-]?key|access[_-]?token|"
    r"auth[_-]?token|credential)")
# Fields whose values are hashes/signatures by design, not secrets.
_HASH_FIELDS = frozenset({"sha256", "signature", "manifest_signature"})
_DNS_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
_LOCAL_SUFFIXES = (".local", ".lan", ".home", ".internal", ".intranet")
_LOCAL_NETS = tuple(ipaddress.ip_network(n) for n in (
    "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
    "169.254.0.0/16", "100.64.0.0/10", "::1/128", "fe80::/10",
    "fc00::/7"))


def judged_sequence(existing: Any, requested: Any) -> Optional[int]:
    """Next anti-replay sequence; never downgrades, never resets."""
    if existing is not None and (
        type(existing) is not int or existing < 1
    ):
        return None
    if requested is None:
        return existing + 1 if existing is not None else 1
    if type(requested) is not int or requested < 1:
        return None
    if existing is not None and requested <= existing:
        return None
    return requested


def judged_versions(value: Any) -> Optional[set]:
    """Exact version filter; a bare string is not a version list."""
    if value is None:
        return None
    if type(value) not in (list, tuple) or not value or len(value) > 1000:
        return None
    out = set()
    for item in value:
        if type(item) is not str or not item.strip() or len(item) > 128:
            return None
        out.add(item.strip())
    return out


def judged_artifact_path(raw: Any, base: Any) -> Optional[Path]:
    """Artifact must be a relative path resolving inside ``base``."""
    if type(raw) is not str or not raw.strip() or len(raw) > MAX_TEXT:
        return None
    text = raw.strip()
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    if "\\" in text or text.startswith(ABSOLUTE_PATH_PREFIXES) or ":" in text.split("/")[0]:
        return None
    candidate = Path(text)
    if candidate.is_absolute() or ".." in candidate.parts:
        return None
    if not isinstance(base, Path):
        return None
    try:
        root = base.resolve()
        resolved = (root / candidate).resolve()
        resolved.relative_to(root)
    except (OSError, RuntimeError, ValueError):
        return None
    if resolved == root:
        return None
    return resolved


def manifest_secret_free(data: Any) -> bool:
    """No secret-shaped key/value anywhere in the to-be-signed body."""
    budget = [_MAX_NODES]

    def walk(value: Any, depth: int, field: str = "") -> bool:
        budget[0] -= 1
        if budget[0] < 0 or depth > _MAX_DEPTH:
            return False
        if type(value) is dict:
            for key, item in value.items():
                if type(key) is not str or len(key) > 256:
                    return False
                if _SECRET_KEY_RE.search(key):
                    return False
                if not walk(item, depth + 1, key):
                    return False
            return True
        if type(value) is list:
            return all(walk(item, depth + 1) for item in value)
        if type(value) is str:
            if len(value) > 65536:
                return False
            if field in _HASH_FIELDS:
                return True
            return not contains_secret(value)
        return type(value) in (int, float, bool) or value is None

    return type(data) is dict and walk(data, 0)


def judged_generated_at(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > 32:
        return None
    try:
        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None
    return value if parsed.year >= 2020 else None


def parse_signing_manifest(text: Any) -> Optional[dict]:
    """Bounded strict-JSON manifest body (dup keys / NaN rejected)."""
    if type(text) is not str or len(text.encode("utf-8", "ignore")) > MAX_MANIFEST_BYTES:
        return None
    ok, data = strict_json_loads(text)
    return data if ok and type(data) is dict else None


def judged_export_format(value: Any) -> Optional[str]:
    return value if type(value) is str and value in ("pem", "base64") else None


exact_flag = exact_bool_or_none  # sole authority (ci-other-cluster-a18)


def same_resolved_path(a: Any, b: Any) -> bool:
    try:  # nosemgrep: jarvis-swallow-exception-return-success
        return Path(a).resolve() == Path(b).resolve()
    except (OSError, RuntimeError, TypeError, ValueError):
        return True  # unjudgeable reads as same: refuse to overwrite


def judged_cert_days(value: Any) -> Optional[int]:
    return int_in_range_or_none(value, 1, MAX_CERT_DAYS)


def judged_san(value: Any) -> Optional[str]:
    """One local SAN: localhost/local name or private/loopback/CGNAT IP.

    Wildcards and public names/IPs are refused: this cert is trusted
    on the owner's phone for LAN use only, so it must never be able
    to impersonate a public site.
    """
    if type(value) is not str or not value or len(value) > 253:
        return None
    text = value.strip().lower()
    if text != value.lower() or "*" in text or "%" in text:
        return None
    try:
        ip = ipaddress.ip_address(text)
    except ValueError:
        ip = None
    if ip is not None:
        if any(ip.version == net.version and ip in net for net in _LOCAL_NETS):
            return str(ip)
        return None
    if text == "localhost":
        return text
    labels = text.split(".")
    if any(not _DNS_LABEL_RE.match(label) for label in labels):
        return None
    if len(labels) == 1 or text.endswith(_LOCAL_SUFFIXES):
        return text
    return None


def judged_extra_sans(value: Any) -> Optional[list]:
    if value is None:
        return []
    if type(value) not in (list, tuple) or len(value) > 64:
        return None
    out = []
    for item in value:
        judged = judged_san(item)
        if judged is None:
            return None
        if judged not in out:
            out.append(judged)
    return out
