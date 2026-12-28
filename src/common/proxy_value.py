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
import unicodedata
import urllib.parse
from typing import Any, Iterable, Optional, Tuple

MAX_PROXY_URL = 2048
MAX_NO_PROXY_ENTRIES = 1000
MAX_NO_PROXY_TEXT = 65536
MAX_TRUSTED_NETWORKS = 1000
_PROXY_SCHEMES = ("http", "https", "socks5", "socks5h")


def _exact_text(value: Any, max_len: int) -> Optional[str]:
    """Exact bounded text; subclass hooks never run (proxy-check-b).

    Surrogates and format/bidi characters are garbage: a judged
    proxy host carrying them crashed httpx IDNA at client build.
    """
    if type(value) is not str or len(value) > max_len:
        return None
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs")
           for ch in value):
        return None
    return value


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
    exact = _exact_text(value, MAX_PROXY_URL + 2)
    if exact is None:
        return None
    text = exact.strip()
    if not text or len(text) > MAX_PROXY_URL or "\\" in text:
        return None
    if any(ch.isspace() for ch in text):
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
    # Host/userinfo shapes httpx crashes on or reads differently
    # (proxy-check-b): %-encoded or empty-label hosts, IPv6 zone
    # ids, empty username, over-long port text.
    if "%" in host or host.startswith(".") or ".." in host:
        return None
    if "@" in parsed.netloc and not parsed.username:
        return None
    hostport = parsed.netloc.rsplit("@", 1)[-1]
    if hostport.startswith("["):
        closing = hostport.find("]")
        port_text = hostport[closing + 2:] if closing >= 0 else ""
    else:
        port_text = hostport.rsplit(":", 1)[-1] \
            if ":" in hostport else ""
    if port_text and (not port_text.isdigit() or len(port_text) > 5):
        return None
    return text


def _normalize_host(host: Any) -> str:
    if _exact_text(host, 1024) is None:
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
    if not normalized or _exact_text(no_proxy, MAX_NO_PROXY_TEXT) is None:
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


def judged_no_proxy_env(value: Any) -> Optional[str]:
    """NO_PROXY text safe to hand a client, bypass intent kept.

    httpx crashes constructing a client when an entry is bracketed
    (``[::1]``) or carries a non-numeric port (``host:banana``).
    The old sanitizer deleted bracketed entries, silently losing
    the operator's bypass; rewriting ``[::1]`` -> ``::1`` and
    ``host:banana`` -> ``host`` keeps the bypass and parses.
    Garbage/oversized input reads None (drop the variable).
    """
    exact = _exact_text(value, MAX_NO_PROXY_TEXT)
    if exact is None:
        return None
    kept = []
    for raw in exact.split(",")[:MAX_NO_PROXY_ENTRIES]:
        entry = raw.strip()
        if not entry:
            continue
        if any(ch.isspace() for ch in entry):
            continue
        if entry.startswith("["):
            closing = entry.find("]")
            if closing <= 0:
                continue
            inner = entry[1:closing]
            if _coerce_ip(inner) is None:
                continue
            entry = inner
        elif entry.count(":") == 1 and "://" not in entry \
                and "/" not in entry:
            host_part, _, port_part = entry.partition(":")
            if not port_part.isdigit():
                entry = host_part
        if entry:
            kept.append(entry)
    return ",".join(kept) or None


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
    if _exact_text(url, 8192) is None:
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
    if type(values) is str:
        items: Iterable[Any] = (values,)
    elif type(values) in (list, tuple):
        # Exact container slice: a subclass __iter__/__len__ hook
        # must never materialize unbounded entries (proxy-check-b).
        items = values[:MAX_TRUSTED_NETWORKS]
    else:
        return ()
    networks = []
    for raw in items:
        if _exact_text(raw, 128) is None:
            continue
        value = raw.strip()
        if not value or "%" in value:
            continue
        try:
            # strict: host bits set (127.0.0.1/8) must not silently
            # widen to the whole /8 the operator never wrote
            # (xff-check); a bare address is its own /32 or /128.
            network = ipaddress.ip_network(value, strict=True)
        except ValueError:
            continue
        # IPv4-mapped IPv6 networks normalize to IPv4 so they match
        # the coerced peers/hops ip_in_networks compares.
        if isinstance(network, ipaddress.IPv6Network) \
                and network.prefixlen >= 96 \
                and network.network_address.ipv4_mapped is not None:
            network = ipaddress.IPv4Network(
                (network.network_address.ipv4_mapped,
                 network.prefixlen - 96))
        if network.prefixlen == 0 or network in networks:
            continue
        networks.append(network)
    return tuple(networks)


def ip_in_networks(addr: Any, networks: Iterable) -> bool:
    """Membership with IPv4-mapped IPv6 coerced to IPv4 first."""
    if type(addr) is str and _exact_text(addr, 128) is not None:
        addr = _coerce_ip(addr.strip().lower())
    elif type(addr) is ipaddress.IPv6Address \
            and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    if type(addr) not in (ipaddress.IPv4Address,
                          ipaddress.IPv6Address):
        return False
    if type(networks) not in (list, tuple):
        return False
    # Exact network objects only: an evil __contains__ must never
    # read as trusted (proxy-check-b).
    return any(type(net) in (ipaddress.IPv4Network,
                             ipaddress.IPv6Network)
               and addr.version == net.version and addr in net
               for net in networks[:MAX_TRUSTED_NETWORKS])


MAX_FORWARDED_FOR = 4096
MAX_FORWARDED_HOPS = 32


def canonical_ip_or_none(value: Any) -> Optional[str]:
    """Canonical IP literal text or None (mapped coerced, zone refused)."""
    if _exact_text(value, 66) is None:
        return None
    text = value.strip()
    if not text or len(text) > 64 or "%" in text:
        return None
    addr = _coerce_ip(text)
    return str(addr) if addr is not None else None


def peer_bucket_or_unknown(value: Any) -> str:
    """Rate-limit bucket identity for a direct peer.

    Real peers are IP literals and canonicalize (mapped/expanded
    forms share one bucket). A short single-line token (testclient)
    is kept; garbage -- newlines, oversized, containers -- reads
    ``unknown`` instead of riding verbatim into bucket keys.
    """
    canonical = canonical_ip_or_none(value)
    if canonical is not None:
        return canonical
    if _exact_text(value, 66) is not None:
        text = value.strip().lower()
        if text and len(text) <= 64 and all(
                ch.isascii() and (ch.isalnum() or ch in "._-")
                for ch in text):
            return text
    return "unknown"


def parse_forwarded_for(value: Any) -> Optional[Tuple]:
    """X-Forwarded-For chain as coerced addresses, or None if malformed.

    Any malformed hop voids the whole header: empty segments,
    zone ids, host:port / bracket forms, oversized headers and
    over-long chains are never skipped-and-trusted (xff-check).
    """
    if _exact_text(value, MAX_FORWARDED_FOR) is None:
        return None
    if not value.strip():
        return None
    hops = value.split(",")
    if len(hops) > MAX_FORWARDED_HOPS:
        return None
    parsed = []
    for hop in hops:
        text = hop.strip()
        if not text or "%" in text:
            return None
        addr = _coerce_ip(text)
        if addr is None:
            return None
        parsed.append(addr)
    return tuple(parsed)


def forwarded_client_ip(peer_host: Any, forwarded_for: Any,
                        trusted_proxies: Any) -> str:
    """Effective client IP, honouring XFF only behind a trusted peer.

    The right-most untrusted hop is the client; a malformed chain
    or untrusted peer reads the canonical peer bucket identity.
    """
    peer = peer_bucket_or_unknown(peer_host)
    networks = trusted_networks(trusted_proxies)
    if not networks or not ip_in_networks(peer, networks):
        return peer
    parsed = parse_forwarded_for(forwarded_for)
    if not parsed:
        return peer
    for addr in reversed(parsed):
        if not ip_in_networks(addr, networks):
            return str(addr)
    return str(parsed[0])
