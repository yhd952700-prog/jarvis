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

from src.common.policy_value import HTTP_SCHEMES
from src.common.policy_value import EMPTY_OR_ROOT_URL_PATHS
from src.common.policy_value import CONTROL_FORMAT_SURROGATE_MARK_PRIVATE_UNASSIGNED_CATEGORIES

import ipaddress
import re
import socket
import unicodedata
import urllib.parse
from typing import Any, Iterable, Optional, Tuple


def _idna_ascii(host: str) -> Optional[str]:
    """IDN host -> A-label via the one IDNA authority (ci38).

    ASCII hosts keep verbatim (underscore proxy hosts are
    legitimate here and httpx accepts them; the IDNA
    authority refuses underscore as a domain label).
    Non-ASCII delegates to idna_host.to_ascii_hostname --
    stdlib IDNA2003 encode mapped fass/ß to another domain.
    """
    if host.isascii():
        # 伪 A-label（xn--a 等）与空标签照收会让 httpx 建
        # 客户端时 IDNA 裸崩（host-check-i，判定归 idna_host）；
        # 单尾点保留既有 NO_PROXY 约定。
        from .idna_host import has_fake_a_label

        core = host[:-1] if host.endswith(".") else host
        if len(host) > 253 or not core or has_fake_a_label(host) \
                or any(not label or len(label) > 63
                       for label in core.split(".")):
            return None
        return host
    from .idna_host import to_ascii_hostname
    try:
        return to_ascii_hostname(host)
    except (UnicodeError, ValueError):
        return None


MAX_PROXY_URL = 2048
MAX_NO_PROXY_ENTRIES = 1000
MAX_NO_PROXY_TEXT = 65536
MAX_TRUSTED_NETWORKS = 1000
# Raw-row scan window wider than the collect cap: garbage or
# duplicate prefixes must not hide true entries (proxy-check-f).
MAX_SCAN_ENTRIES = 10000
_UNICODE_DOTS = "\u3002\uff0e\uff61"


def _host_punct_garbage(host: str) -> bool:
    """Injection/entity punctuation is not a host identity.

    ``alice&ampbob`` / ``alice;bob`` / ``alice|bob`` and Unicode
    sentence dots rode as second spellings of a host (the dot
    forms IDNA-fold to the true host downstream). Legit proxy
    hosts are letters/marks/digits plus ``-._`` (underscore
    kept); IPv6 colons are judged by the IP branch, not here.
    """
    return any(ch not in "-._"
               and unicodedata.category(ch)[0] in "PSZ"
               for ch in host)


_PROXY_SCHEMES = ("http", "https", "socks5", "socks5h")


def _exact_text(value: Any, max_len: int) -> Optional[str]:
    """Exact bounded text; subclass hooks never run (proxy-check-b).

    Surrogates and format/bidi characters are garbage: a judged
    proxy host carrying them crashed httpx IDNA at client build.
    """
    if type(value) is not str or len(value) > max_len:
        return None
    # Enclosing marks (Me), private-use (Co), unassigned (Cn) and
    # variation selectors are invisible shadow suffixes on a host /
    # identity (proxy-check-c); legit proxy text never carries them.
    if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_MARK_PRIVATE_UNASSIGNED_CATEGORIES
           or "\u20d0" <= ch <= "\u20f0"
           or "\ufe20" <= ch <= "\ufe2f"
           or "\ufe00" <= ch <= "\ufe0f"
           or "\U000e0100" <= ch <= "\U000e01ef"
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
    if parsed.path not in EMPTY_OR_ROOT_URL_PATHS or parsed.query or parsed.fragment:
        return None
    # Host/userinfo shapes httpx crashes on or reads differently
    # (proxy-check-b): %-encoded or empty-label hosts, IPv6 zone
    # ids, empty username, over-long port text.
    if "%" in host or host.startswith(".") or ".." in host:
        return None
    if _coerce_ip(host) is None and _host_punct_garbage(host):
        return None
    if parsed.username:
        from src.common.grant_value import _named_entity_shadow

        if _named_entity_shadow(parsed.username):
            return None
    if "@" in parsed.netloc and not parsed.username:
        return None
    # Unencoded second @ / bad %-escape in userinfo: parsers split
    # or decode userinfo differently than httpx (proxy-check-d).
    if parsed.netloc.count("@") > 1:
        return None
    if "@" in parsed.netloc and re.search(
            r"%(?![0-9a-fA-F]{2})",
            parsed.netloc.rsplit("@", 1)[0]):
        return None
    # Bracket hosts must be IP literals (IPvFuture [v1...] crashes
    # httpx), and name hosts must IDNA-encode: leading combining
    # marks and over-long labels/domains judged good here crashed
    # httpx client build (proxy-check-d).
    if parsed.netloc.rsplit("@", 1)[-1].startswith("[") \
            and _coerce_ip(host) is None:
        return None
    if _coerce_ip(host) is None:
        bare_host = host.lower().rstrip(".")
        if len(bare_host) > 253 or any(
                label and unicodedata.category(label[0]) == "Mn"
                for label in bare_host.split(".")):
            return None
        if _idna_ascii(bare_host) is None:
            return None
    # Shadow host identities (proxy-check-c): fullwidth spelling
    # crashes httpx IDNA, a mixed homoglyph host is a different
    # domain than it reads as, and inet_aton numeric spellings
    # (0x7f000001 / 2130706433 / 0177.0.0.1 / 127.1) resolve to an
    # IP while every identity check reads a name. Reserved
    # placeholders and Windows device labels are not proxy hosts.
    if unicodedata.normalize("NFKC", host) != host:
        return None
    from src.common.path_value import _RESERVED_STEMS, mixed_homoglyph

    if mixed_homoglyph(host) or (
            parsed.username and mixed_homoglyph(parsed.username)):
        return None
    bare = host.lower().rstrip(".")
    if bare in ("null", "none", "undefined"):
        return None
    # Leet reserved host (ci-vault-security-cluster7):
    # nu11/n0ne/undef1ned posed beside the exact placeholder
    # host already refused above.
    from src.common.catalog_value import _leet_reserved_refused
    if _leet_reserved_refused(bare):
        return None
    if "." not in bare and bare.upper() in _RESERVED_STEMS:
        return None
    labels = bare.split(".")
    if all(label.isdigit() or (
            label.startswith("0x") and len(label) > 2
            and all(ch in "0123456789abcdef" for ch in label[2:]))
            for label in labels):
        try:
            canonical = str(ipaddress.IPv4Address(bare)) == bare
        except ValueError:
            canonical = False
        if not canonical:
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
    value = unicodedata.normalize(
        "NFKC", host.strip()).lower()
    for dot in _UNICODE_DOTS:
        value = value.replace(dot, ".")
    value = value.rstrip(".")
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    if "%" in value and _coerce_ip(value.split("%", 1)[0]) is not None:
        value = value.split("%", 1)[0]
    # IDN and punycode spellings are one host (proxy-check-d).
    if not value.isascii():
        judged = _idna_ascii(value)
        if judged is not None:
            value = judged
    return value


_NUMERIC_HOST = re.compile(r"^[0-9a-fx.]+$")


def _coerce_ip(value: str):
    try:
        addr = ipaddress.ip_address(value)
    except ValueError:
        # inet_aton spellings (2130706433 / 0x7f000001 / 127.1 / 0)
        # are the same host as the canonical IP to every resolver;
        # identity checks must read them as that IP (proxy-check-d).
        lowered = value.lower()
        if not _NUMERIC_HOST.match(lowered) \
                or not any(ch.isdigit() for ch in lowered):
            return None
        try:
            return ipaddress.IPv4Address(socket.inet_aton(lowered))
        except OSError:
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
    if not normalized or type(no_proxy) is not str \
            or len(no_proxy) > MAX_NO_PROXY_TEXT:
        return False
    host_ip = _coerce_ip(normalized)
    seen = set()
    for raw in no_proxy.split(",")[:MAX_SCAN_ENTRIES]:
        # Per-entry isolation (proxy-check-c): one garbage entry
        # must not void the whole bypass list; fullwidth entries
        # fold to the host the operator meant.
        if _exact_text(raw, 1024) is None:
            continue
        entry = unicodedata.normalize("NFKC", raw.strip()).lower()
        if not entry or entry in seen:
            continue
        seen.add(entry)
        if entry == "*":
            return True
        if "://" in entry:
            entry = entry.split("://", 1)[1].split("/", 1)[0]
            if "@" in entry:
                entry = entry.rsplit("@", 1)[1]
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
        if not entry_host or (
                _coerce_ip(entry_host) is None
                and _host_punct_garbage(entry_host)):
            continue
        from src.common.path_value import mixed_homoglyph

        if mixed_homoglyph(entry_host):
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
    if type(value) is not str or len(value) > MAX_NO_PROXY_TEXT:
        return None
    kept = []
    seen = set()
    for raw in value.split(",")[:MAX_SCAN_ENTRIES]:
        if len(kept) >= MAX_NO_PROXY_ENTRIES:
            break
        # Per-entry isolation + fullwidth fold (proxy-check-c): a
        # fullwidth entry handed to httpx verbatim crashes client
        # build (invalid IDNA), and one garbage entry must not
        # void the whole bypass list.
        if _exact_text(raw, 1024) is None:
            continue
        entry = unicodedata.normalize("NFKC", raw.strip())
        if not entry:
            continue
        if any(ch.isspace() for ch in entry):
            continue
        from src.common.path_value import mixed_homoglyph

        if mixed_homoglyph(entry):
            continue
        # Scheme/path entries mount in httpx as patterns that
        # never match the host: bypass silently lost. Rewrite to
        # the host the operator meant (CIDR entries keep,
        # normalized to the network address).
        if "://" in entry:
            entry = entry.split("://", 1)[1].split("/", 1)[0]
            if "@" in entry:
                entry = entry.rsplit("@", 1)[1]
        elif "/" in entry:
            try:
                entry = str(ipaddress.ip_network(entry, strict=False))
                if entry.lower() not in seen:
                    seen.add(entry.lower())
                    kept.append(entry)
                continue
            except ValueError:
                entry = entry.split("/", 1)[0]
        if not entry or "@" in entry:
            continue
        if entry == "*":
            if entry not in seen:
                seen.add(entry)
                kept.append(entry)
            continue
        if entry.startswith("["):
            closing = entry.find("]")
            if closing <= 0:
                continue
            inner = entry[1:closing].split("%", 1)[0]
            addr = _coerce_ip(inner)
            if addr is None:
                continue
            entry = str(addr)
        elif _coerce_ip(entry.split("%", 1)[0]) is not None \
                and (":" in entry or "%" in entry
                     or entry.replace(".", "").isdigit()
                     or entry.lower().startswith("0x")):
            # IP literal (incl. inet_aton spelling / zone id):
            # canonical form is what httpx patterns match.
            entry = str(_coerce_ip(entry.split("%", 1)[0]))
        else:
            # Host entry: ports never match httpx patterns
            # (443/99999/0/080 all miss, host:port:port crashes
            # client build), and *./leading-dot/trailing-dot
            # forms miss the apex. Bare host keeps the bypass
            # (proxy-check-d).
            entry = entry.split(":", 1)[0]
            entry = entry.lstrip("*").lstrip(".").rstrip(".")
            if not entry or len(entry) > 253 or any(
                    label and unicodedata.category(label[0]) == "Mn"
                    for label in entry.split(".")):
                continue
            judged_entry = _idna_ascii(entry)
            if judged_entry is None:
                continue
            entry = judged_entry
        if entry and _coerce_ip(entry) is None \
                and _host_punct_garbage(entry):
            continue
        if entry and entry.lower() not in seen:
            seen.add(entry.lower())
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
    if scheme not in HTTP_SCHEMES or not host:
        return None
    from src.common.loopback import is_loopback_host

    if is_loopback_host(host) or is_loopback_host(host.rstrip(".")):
        return None
    # RFC 6761: *.localhost resolves loopback (proxy-check-c);
    # the bind-face authority does not claim the name, but a
    # credential request to it must never ride a proxy.
    from src.common.path_value import filler_or_noncharacter

    if filler_or_noncharacter(host) or (
            _coerce_ip(host) is None and _host_punct_garbage(
                host.replace(":", ""))):
        return None
    bare_host = unicodedata.normalize(
        "NFKC", host).lower()
    for dot in _UNICODE_DOTS:
        bare_host = bare_host.replace(dot, ".")
    bare_host = bare_host.rstrip(".")
    if bare_host == "localhost" or bare_host.endswith(".localhost"):
        return None
    addr = _coerce_ip(host.lower().rstrip("."))
    if addr is not None and (addr.is_unspecified or addr.is_loopback):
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
        items = values[:MAX_SCAN_ENTRIES]
    else:
        return ()
    networks = []
    for raw in items:
        if len(networks) >= MAX_TRUSTED_NETWORKS:
            break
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
    # Trust-everything reassembled from pieces (two /1 halves,
    # four /2 quarters) is the refused /0 by another spelling:
    # drop that version whole, XFF reads untrusted (proxy-check-d).
    for version in (4, 6):
        same = [net for net in networks if net.version == version]
        if same and list(ipaddress.collapse_addresses(same))[0] \
                .prefixlen == 0:
            networks = [net for net in networks
                        if net.version != version]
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
               for net in networks[:MAX_SCAN_ENTRIES])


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


_HTTPS_TLS_MODES = ("acme_public", "local_ca", "owner_cert")


def judged_https_site_exposure(space: Any, hostname: Any,
                               backend_host: Any, tls_mode: Any,
                               owner_approved_exposure: Any,
                               admin_loopback_only: Any,
                               http_redirect_to_https: Any,
                               on_demand_tls: Any,
                               on_demand_allowlist: Any,
                               renewal_managed: Any) -> Optional[str]:
    """HTTPS site exposure admission (Caddy audit 20261229).

    Caddy's lesson is TLS by default with managed renewal --
    but its admin API can rewrite the whole config and
    on-demand TLS mints certificates for names strangers
    present. Jarvis admits a public HTTPS site only for a
    named Space and hostname, a loopback backend, a
    registered TLS mode (never plaintext), owner-approved
    exposure, loopback-only admin, HTTP->HTTPS redirect,
    allowlisted on-demand TLS, and managed renewal.
    Garbage reads None and never serves.
    """
    for flag in (owner_approved_exposure, admin_loopback_only,
                 http_redirect_to_https, on_demand_tls,
                 on_demand_allowlist, renewal_managed):
        if not isinstance(flag, bool):
            return None
    if not isinstance(space, str) or not space.strip() \
            or len(space) > 128:
        return None
    if space.strip() == "*":
        return "refuse_wildcard_space"
    if not isinstance(hostname, str) or not hostname.strip() \
            or len(hostname) > 253 or " " in hostname \
            or "/" in hostname or ":" in hostname:
        return None
    host = hostname.strip().lower()
    if host.startswith("*.") or host == "*":
        return "refuse_wildcard_hostname"
    if not isinstance(backend_host, str) \
            or not backend_host.strip():
        return None
    if not isinstance(tls_mode, str):
        return None
    if tls_mode == "plaintext":
        return "refuse_plaintext_site"
    if tls_mode not in _HTTPS_TLS_MODES:
        return None
    if not owner_approved_exposure:
        return "refuse_exposure_not_approved"
    if not admin_loopback_only:
        return "refuse_admin_exposed"
    backend = backend_host.strip().lower()
    if backend != "localhost":
        try:
            addr = ipaddress.ip_address(backend)
        except ValueError:
            return "refuse_nonlocal_backend"
        if not addr.is_loopback:
            return "refuse_nonlocal_backend"
    if not http_redirect_to_https:
        return "refuse_no_https_redirect"
    if on_demand_tls and not on_demand_allowlist:
        return "refuse_on_demand_without_allowlist"
    if not renewal_managed:
        return "refuse_unmanaged_renewal"
    return "serve_https_site"


def https_site_may_serve(**kwargs: Any) -> bool:
    return judged_https_site_exposure(**kwargs) == "serve_https_site"
