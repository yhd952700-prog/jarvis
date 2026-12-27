"""Desktop probe judgement (desktop-check).

``src/desktop/probe.py`` took caller/stored values straight into
urllib/socket: container URLs crashed ``http_json`` (documented
never-raises), ``file://`` was actually read then crashed on a
``None`` status, garbage timeouts crashed or hung, ``True``/``0``
read as a free port, garbage ports/hosts crashed bind, ``pick_port``
crashed past 65535, bare-string port lists iterated characters
into URLs (container repr rode the exception), and tampered
``getaddrinfo`` shapes crashed ``lan_addresses`` while ``0.0.0.0``
read as a LAN address. This module is the single authority;
port/timeout judgement delegates to ``show_value``/``timeout_value``.
"""
from __future__ import annotations

import ipaddress
import re
from typing import Any
from urllib.parse import urlsplit

from .show_value import judged_port
from .timeout_value import timeout_seconds_or_default

__all__ = [
    "judged_probe_method",
    "judged_probe_params",
    "judged_probe_space",
    "lan_ip_or_none",
    "owner_label_text",
    "pid_or_none",
    "probe_count_or_none",
    "probe_host_or_none",
    "probe_port_or_none",
    "probe_ports",
    "probe_timeout",
    "probe_error_parts",
    "probe_url_or_none",
]

_MAX_URL = 2048
_HOST_RE = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?$")


def probe_port_or_none(value: Any) -> int | None:
    """Real int port 1..65535 (delegates show_value), else None."""
    return judged_port(value)


def probe_timeout(value: Any, default: float = 3.0) -> float:
    """Judged probe timeout capped at 60s, else the safe default."""
    return timeout_seconds_or_default(value, default, high=60.0)


def probe_url_or_none(value: Any) -> str | None:
    """Bounded http(s) URL with a host and no credentials, else None.

    Probe targets are gateway base URLs (loopback or LAN); other
    schemes (file/ftp/data) are never probed.
    """
    if not isinstance(value, str) or not value or len(value) > _MAX_URL:
        return None
    if value != value.strip() or any(ord(c) < 33 or ord(c) == 127 for c in value):
        return None
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    if parts.username or parts.password:
        return None
    if port is not None and probe_port_or_none(port) is None:
        return None
    return value


def probe_host_or_none(value: Any) -> str | None:
    """Bounded IP/hostname token for bind probes, else None."""
    if not isinstance(value, str):
        return None
    host = value.strip()
    if not host or len(host) > 253:
        return None
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass
    if ".." in host or not _HOST_RE.match(host):
        return None
    return host


def probe_count_or_none(value: Any) -> int | None:
    """Real int scan count 1..10000, else None (bool never count)."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 10000 else None


def probe_ports(value: Any) -> list[int]:
    """Judged ports from a true list/tuple/range; text never iterates."""
    if not isinstance(value, (list, tuple, range)):
        return []
    out: list[int] = []
    for item in list(value)[:256]:
        port = probe_port_or_none(item)
        if port is not None and port not in out:
            out.append(port)
    return out


def pid_or_none(value: Any) -> int | None:
    """Real int pid 1..2**31-1, else None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 2**31 - 1 else None


def lan_ip_or_none(value: Any) -> str | None:
    """Usable LAN IPv4 text; loopback/link-local/multicast/
    unspecified/reserved never read as a LAN address."""
    if not isinstance(value, str):
        return None
    try:
        parsed = ipaddress.ip_address(value.strip())
    except ValueError:
        return None
    if parsed.version != 4 or parsed.is_loopback or parsed.is_link_local \
            or parsed.is_multicast or parsed.is_unspecified or parsed.is_reserved:
        return None
    return str(parsed)


def owner_label_text(value: Any) -> str:
    """Bounded single-line owner label; container repr never rides."""
    if not isinstance(value, str):
        return ""
    text = " ".join(value.split())
    return text[:300]


# --- probe-check: dual-engine probe contract shapes ---
# dependency_probe / pid_probe adapters took tampered shapes
# straight through (container space repr into envelope,
# unhashable/unknown method crash/echo, bare/secret params,
# huge space, non-mapping unwrap crash, container error repr,
# transport/sidecar raw echo, garbage envelope touching the
# sidecar, non-mapping outcome crash). Judgement delegates to
# failure_value; garbage fails closed, nothing echoes.

def judged_probe_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_probe_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_probe_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def probe_error_parts(error, label):
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts
