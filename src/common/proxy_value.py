"""Proxy shape sole authority (proxy-check 20261226).

Covers explicit proxy URLs, environment proxy selection, NO_PROXY
bypass judgement, and trusted-proxy network parsing. Before this,
``provider_value.proxy_or_none`` accepted any single-line string
(``javascript:evil`` / bare ``127.0.0.1:7890`` / bad ports rode into
httpx and crashed or silently direct-connected while the SSRF guard
had already skipped its DNS layer as "proxied"), the OAuth env-proxy
helper fell back across schemes and ignored NO_PROXY wildcards, and
trusted-proxy config was iterated per character when given a bare
string. Garbage here always reads as *no proxy / not bypassed / not
trusted* -- fail-closed for credential-bearing requests.
"""
from __future__ import annotations

import ipaddress
import urllib.parse
from typing import Any, Iterable, Optional, Tuple

MAX_PROXY_URL = 2048
MAX_NO_PROXY_ENTRIES = 1000
MAX_TRUSTED_NETWORKS = 1000
_PROXY_SCHEMES = ("http", "https", "socks5", "socks5h")


def proxy_url_or_none(value: Any) -> Optional[str]:
    """A real proxy URL or None.

    Only http/https/socks5/socks5h with a host, a valid port when
    present, and no path/query/fragment (httpx would silently ignore
    or misroute those). Proxy credentials in userinfo are legitimate
    and kept; they must never be logged by callers. A bare
    ``host:port`` reads as no proxy: httpx rejects it as an unknown
    scheme, so accepting it here would promise a proxy that never
    carries the request.
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_PROXY_URL:
        return None
    if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F
           for ch in text):
        return None
    try:
        parsed = urllib.parse.urlparse(text)
        port = parsed.port
        host = parsed.hostname
    except ValueError:
        return None
    if parsed.scheme.lower() not in _PROXY_SCHEMES or not host:
        return None
    if port is not None and not 1 <= port <= 65535:
        return None
    if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        return None
    return text


def _normalize_host(host: Any) -> str:
    if not isinstance(host, str):
        return ""
    value = host.strip().lower().rstrip(".")
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    return value


def _coerce_ip(value: str):
    try:
        addr = ipaddress.ip_address(value)
    except ValueError:
        return None
    if isinstance(addr, ipaddress.IPv6Address) \
            and addr.ipv4_mapped is not None:
        return addr.ipv4_mapped
    return addr


def no_proxy_bypasses(host: Any, no_proxy: Any) -> bool:
    """Whether NO_PROXY makes some in-use client bypass ``host``.

    Union of urllib and httpx readings (suffix, ``*``, ``*.domain``,
    ``host:port``), plus CIDR and scheme-prefixed entries read as the
    operator's bypass intent. Wider bypass is fail-closed on both
    consumers: the SSRF guard then does its DNS layer, and the OAuth
    transport direct-connects instead of sending credentials through
    a proxy the operator told it to skip.
    """
    normalized = _normalize_host(host)
    if not normalized or not isinstance(no_proxy, str):
        return False
    host_ip = _coerce_ip(normalized)
    for raw in no_proxy.split(",")[:MAX_NO_PROXY_ENTRIES]:
        entry = raw.strip().lower()
        if not entry:
            continue
        if entry == "*":
            return True
        if "://" in entry:
            entry = entry.split("://", 1)[1].split("/", 1)[0]
        if "/" in entry:
            try:
                network = ipaddress.ip_network(entry, strict=False)
            except ValueError:
                continue
            if host_ip is not None and host_ip.version == network.version \
                    and host_ip in network:
                return True
            continue
        if entry.startswith("["):
            closing = entry.find("]")
            entry_host = entry[1:closing] if closing > 0 else entry
        elif entry.count(":") == 1:
            entry_host = entry.split(":", 1)[0]
        else:
            entry_host = entry
        entry_host = _normalize_host(entry_host.lstrip("*.").lstrip("."))
        if not entry_host:
            continue
        entry_ip = _coerce_ip(entry_host)
        if host_ip is not None and entry_ip is not None:
            if host_ip == entry_ip:
                return True
            continue
        if normalized == entry_host \
                or normalized.endswith("." + entry_host):
            return True
    return False


def env_proxy_for_url(url: Any) -> Optional[str]:
    """Environment proxy for ``url`` or None (direct).

    Exact scheme only -- no cross-scheme fallback, matching
    ``net_guard.request_uses_proxy``: only ``HTTP_PROXY`` set means
    https requests direct-connect in urllib/httpx trust_env, and
    explicitly mounting that proxy for an https credential request
    would route it somewhere the operator never configured for
    https. Loopback/unspecified targets never proxy. A garbage
    proxy value reads as direct, never mounts.
    """
    if not isinstance(url, str):
        return None
    try:
        parsed = urllib.parse.urlparse(url.strip())
        host = parsed.hostname or ""
        scheme = (parsed.scheme or "").lower()
    except ValueError:
        return None
    if scheme not in ("http", "https") or not host:
        return None
    from src.common.loopback import is_loopback_host

    if is_loopback_host(host):
        return None
    addr = _coerce_ip(host.lower())
    if addr is not None and addr.is_unspecified:
        return None
    try:
        import urllib.request as _request

        proxies = _request.getproxies()
    except Exception:  # noqa: BLE001 - proxy judgement failure = direct
        return None
    proxy = proxy_url_or_none(proxies.get(scheme))
    if proxy is None:
        return None
    if no_proxy_bypasses(host, proxies.get("no") or ""):
        return None
    return proxy


def trusted_networks(values: Any) -> Tuple:
    """Trusted-proxy networks from config shapes.

    A bare string is one entry (never iterated per character);
    non-string items are skipped, never str()-ified. ``/0``
    trust-everything networks are refused: honouring X-Forwarded-For
    from any peer defeats the protection this config exists for, so
    an explicit ``0.0.0.0/0`` must not silently open it.
    """
    if isinstance(values, str):
        items: Iterable[Any] = (values,)
    elif isinstance(values, (list, tuple)):
        items = values
    else:
        return ()
    networks = []
    for raw in list(items)[:MAX_TRUSTED_NETWORKS]:
        if not isinstance(raw, str):
            continue
        value = raw.strip()
        if not value:
            continue
        try:
            network = ipaddress.ip_network(value, strict=False)
        except ValueError:
            continue
        if network.prefixlen == 0:
            continue
        networks.append(network)
    return tuple(networks)


def ip_in_networks(addr: Any, networks: Iterable) -> bool:
    """Membership with IPv4-mapped IPv6 coerced to IPv4 first."""
    if isinstance(addr, str):
        addr = _coerce_ip(addr.strip().lower())
    elif isinstance(addr, ipaddress.IPv6Address) \
            and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    if addr is None:
        return False
    return any(addr.version == net.version and addr in net
               for net in networks)
