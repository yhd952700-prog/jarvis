"""Provider shape sole authority (provider-check 20261226).

Covers model-provider identity/config/capability/health/registration
shapes. Provider-id canonicalization stays in
``provider_normalization``; pricing judgement stays in
``price_value``/``Pricing``; research-provider selection stays in
``research_value``. Garbage is never str()-ified into a provider
name, a credential header, a base URL, or a "real" honesty verdict:
a list api_key must never become the repr ``"['sk-x']"`` in an
Authorization header, and ``"false"`` must never read as a
capability, a healthy circuit, or an enabled anything.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, HTTP_SCHEMES, DOT_SEGMENTS

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import EMPTY_DOT_SEGMENTS

import math
import re
import unicodedata
import urllib.parse
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from src.common.policy_value import true_bool
from src.common.policy_value import exact_str_or_empty as _exact_str_or_empty
from src.common.policy_value import UNASSIGNED_PRIVATE_MARK_CATEGORIES
from src.common.policy_value import SPACE_JOINER_CHARS
from src.common.principal_names import RESERVED_PRINCIPAL_IDENTITIES \
    as _RESERVED_IDENTITIES  # sole authority (ci-guard-value-cluster31)
request_text_or_empty = _exact_str_or_empty  # sole authority: policy_value.exact_str_or_empty (ci-other-cluster-a21)

MAX_NAME = 128
MAX_MODEL = 256
MAX_API_KEY = 8192
MAX_BASE_URL = 2048
MAX_CREDENTIAL_REF = 512
MAX_HEALTH_KEY = 512
MAX_REASON = 64
MAX_CHAIN = 64
MAX_LISTENERS = 64
MAX_HEALTH_STATES = 1000
TIMEOUT_LOW = 0.1
TIMEOUT_HIGH = 3600.0


def _unsafe_text(text: str) -> bool:
    # Cc/Cf/Cs/Zl/Zp (bidi/zero-width/surrogate) never ride a
    # provider identity/display field (provider-check-g); ZWNJ/ZWJ
    # stay legal in names. CGJ/noncharacters split shadow
    # identities too (h); variation selectors stay legal in body
    # text (emoji) but not identity fields (_unsafe_identity).
    return any(
        (unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
         and ch not in JOINER_CHARS)
        or ch == "\u034f"
        or 0xFDD0 <= ord(ch) <= 0xFDEF
        or ord(ch) & 0xFFFE == 0xFFFE
        for ch in text)


def _unsafe_identity(text: str) -> bool:
    # PUA/unassigned/enclosing/leading-mark/edge-joiner shadow
    # glyphs split one identity into two (j).
    if text and (unicodedata.category(text[0]).startswith("M")
                 or text[0] in JOINER_CHARS
                 or text[-1] in JOINER_CHARS):
        return True
    return _unsafe_text(text) or any(
        "\ufe00" <= ch <= "\ufe0f"
        or "\U000e0100" <= ch <= "\U000e01ef"
        or unicodedata.category(ch) in UNASSIGNED_PRIVATE_MARK_CATEGORIES
        for ch in text)


def _secret_shaped(text: str) -> bool:
    # Separator-split secret is the same secret (j); judgement
    # delegates the org authority, no local copy.
    from src.common.org_value import _split_secret

    return _split_secret(text)


def _mixed_lookalike_script(text: str) -> bool:
    # Cyrillic/Greek lookalikes mixed into a Latin identity are a
    # shadow spelling (i); single-script names (café, Chinese,
    # pure Cyrillic) stay legitimate.
    scripts = set()
    for ch in text:
        if not ch.isalpha():
            continue
        name = unicodedata.name(ch, "")
        for script in ("LATIN", "CYRILLIC", "GREEK"):
            if name.startswith(script):
                scripts.add(script)
    return "LATIN" in scripts and len(scripts) > 1


def _single_line(value: Any, max_len: int,
                 *, allow_secret: bool = False,
                 identity: bool = False,
                 allow_vault_scheme: bool = False) -> str:
    if type(value) is not str or len(value) > max_len + 1024:
        # Raw length first: giant padding was strip-scanned
        # unbounded before the cap applied (g).
        return ""
    # Canonical identity (h/i): NFKC + Zs folding so NFD/NBSP/
    # fullwidth spellings are one provider/model, not shadow
    # identities; pure combining marks/ZWJ have no visible
    # substance, and a secret split by a space still reads
    # secret compacted.
    if any(unicodedata.category(ch) == "Cc" for ch in value):
        return ""
    text = unicodedata.normalize("NFKC", value)
    text = " ".join(
        "".join(" " if unicodedata.category(ch) == "Zs" else ch
                for ch in text).split())
    if not text or len(text) > max_len:
        return ""
    if _unsafe_identity(text):
        return ""
    if all(unicodedata.category(ch).startswith("M")
           or ch in SPACE_JOINER_CHARS for ch in text):
        return ""
    if identity:
        # Reserved spellings impersonate absence/attribution and
        # pure punctuation has no identity substance (i); free
        # text keeps ordinary words.
        from src.common.catalog_value import _encoded_variant_refused
        from src.common.path_value import (
            _windows_alias_stem, mixed_homoglyph)
        from src.common.principal_names import (
            identity_shape_refused, overlay_mark_refused,
            reserved_principal_identity)
        from src.common.vault_value import _unwrapped

        # Variant/wrapped/overlay/homoglyph single-token spelling
        # poses beside the bare identity (l); judgement delegates
        # the catalog/principal/path/vault authorities, spaced
        # display phrases keep.
        shape_text = text[len("vault://"):]
        if not (allow_vault_scheme is True
                and text.startswith("vault://")):
            shape_text = text
        if _encoded_variant_refused(text) \
                or identity_shape_refused(shape_text) \
                or overlay_mark_refused(text) \
                or mixed_homoglyph(text) \
                or (" " not in text and _unwrapped(text) != text):
            return ""
        if text.casefold() in _RESERVED_IDENTITIES \
                or reserved_principal_identity(text) \
                or _windows_alias_stem(text) \
                or re.search(r"%[0-9a-fA-F]{2}", text) \
                or text.endswith(".") or text.startswith(":") \
                or text.endswith(":") or "::" in text \
                or re.search(r":(?:ads|\$data)\Z", text, re.I) \
                or any(seg in DOT_SEGMENTS
                       for seg in text.replace("\\", "/").split("/")) \
                or _mixed_lookalike_script(text) \
                or (len(text) > 1 and all(
                    unicodedata.category(ch).startswith("P")
                    or ch == " " for ch in text)):
            return ""
    # A bare email is a legitimate identity, not a credential
    # (l; principal-check-o keep list): the secret shape must
    # not refuse the identity face. Labelled PII rides no text
    # face (l); judgement delegates the redaction authority.
    bare_email = identity and re.fullmatch(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    if allow_secret is not True and not bare_email and (
            _secret_shaped(text)
            or _secret_shaped(text.replace(" ", ""))):
        return ""
    if allow_secret is not True and not bare_email:
        from src.common.redaction import pii_violations

        if pii_violations(text):
            return ""
    return text


def name_or_default(value: Any, default: str = "provider") -> str:
    # Garbage/secret defaults never ride either (h).
    return _single_line(value, MAX_NAME, identity=True) \
        or _single_line(default, MAX_NAME, identity=True) or "provider"


def model_or_default(value: Any, default: str = "default") -> str:
    return _single_line(value, MAX_MODEL, identity=True) \
        or _single_line(default, MAX_MODEL, identity=True) or "default"


def model_or_none(value: Any) -> Optional[str]:
    return _single_line(value, MAX_MODEL, identity=True) or None


def credential_ref_or_none(value: Any) -> Optional[str]:
    text = _single_line(value, MAX_CREDENTIAL_REF, identity=True,
                        allow_vault_scheme=True)
    if not text or "\\" in text or text.startswith("/"):
        return None
    # Traversal segments escape the vault prefix (h); nested
    # refs like connctr/github stay legitimate.
    # vault://space/ref is the canonical credential ref shape;
    # the empty segment is the scheme separator, not traversal.
    body = text[len("vault://"):] if text.startswith("vault://") else text
    if not body or any(segment in EMPTY_DOT_SEGMENTS
                       for segment in body.split("/")):
        return None
    # Encoded traversal/separator segments escape the vault
    # prefix the same way (j).
    if any(urllib.parse.unquote(segment) in DOT_SEGMENTS
           or "/" in urllib.parse.unquote(segment)
           or "\\" in urllib.parse.unquote(segment)
           for segment in body.split("/")):
        return None
    # Windows alias segments (CON/ADS/trailing dot) read a
    # different vault entry on Windows (i); judgement delegates
    # path_value, nested refs stay legitimate.
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.path_value import alias_component_or_none
    from src.common.principal_names import overlay_mark_refused
    from src.common.vault_value import _unwrapped

    # Wrapped/variant/overlay segments address a second vault
    # entry beside the bare ref (l).
    if any(alias_component_or_none(segment) is None
           or _unwrapped(segment) != segment
           or _encoded_variant_refused(segment)
           or overlay_mark_refused(segment)
           for segment in body.split("/")):
        return None
    return text


def api_key_or_empty(value: Any) -> str:
    """Only a real string key counts; whitespace/control inside a
    key makes it garbage (it would break or smuggle headers)."""
    if type(value) is not str or len(value) > MAX_API_KEY + 1024:
        return ""
    key = value.strip()
    if not key or len(key) > MAX_API_KEY:
        return ""
    if any(ch.isspace() for ch in key) or _unsafe_identity(key) \
            or not key.isascii():
        # Fullwidth/non-ASCII keys are a shadow credential, never
        # a header value (i).
        return ""
    return key


def base_url_or_none(value: Any) -> Optional[str]:
    """http(s) URL with a host only; ``javascript:``/repr/list read
    as no base URL, never as an endpoint."""
    text = _single_line(value, MAX_BASE_URL)
    if not text or any(ch.isspace() for ch in text) or "\\" in text:
        return None
    try:
        parsed = urllib.parse.urlparse(text)
    except ValueError:
        return None
    if parsed.scheme not in HTTP_SCHEMES or not parsed.hostname:
        return None
    # Credentials/query/fragment never belong in a base URL: userinfo
    # would ride into endpoint echoes, a query breaks path joining and
    # can carry a secret, a fragment is never sent. Same rule the
    # gateway save path already enforces (discovery-check).
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        return None
    try:
        port = parsed.port
    except ValueError:
        # :99999 / :abc judged valid and rode to the transport
        # (discovery-check d); a garbage port is no base URL.
        return None
    if port == 0:
        return None
    # Host label shape (h): empty/hyphen-edge labels, %-encoded
    # hosts and numeric garbage (999.999.999.999) rode as DNS
    # names. Numeric judgement delegates discovery_value;
    # localhost/IP/single-label LAN/trailing dot stay legitimate.
    host = parsed.hostname
    if not _host_ok(host):
        return None
    # Traversal segments escape the configured base path (i),
    # encoded or plain.
    if any(urllib.parse.unquote(segment) in DOT_SEGMENTS
           or "/" in urllib.parse.unquote(segment)
           or "\\" in urllib.parse.unquote(segment)
           for segment in parsed.path.split("/")):
        return None
    # Empty path segments and split-secret path text ride into
    # endpoint echoes/joining (j); a trailing slash keeps.
    # Wrapped/variant segments are a second endpoint spelling
    # (l); judgement delegates catalog/vault authorities.
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.vault_value import _unwrapped

    if "//" in parsed.path or _secret_shaped(
            urllib.parse.unquote(parsed.path)) \
            or any(segment and (_unwrapped(segment) != segment
                                or _encoded_variant_refused(segment))
                   for segment in parsed.path.split("/")):
        return None
    # Canonical endpoint (i): scheme/host case and the default
    # port are one identity, path case is preserved.
    scheme = parsed.scheme.lower()
    netloc = f"[{host}]" if ":" in host else host
    if port and port != (443 if scheme == "https" else 80):
        netloc = f"{netloc}:{port}"
    return urllib.parse.urlunparse(
        (scheme, netloc, parsed.path, "", "", ""))


def _host_ok(host: str) -> bool:
    if "%" in host and ":" not in host:
        return False
    if ":" in host:  # IPv6 literal
        return True
    from src.common.discovery_value import numeric_host_ok

    if not numeric_host_ok(host):
        return False
    if len(host.rstrip(".")) > 253:
        return False
    labels = host.rstrip(".").split(".")
    # Variant-dot/punctuation labels (api。example。com) are a
    # second host spelling (l); unicode-letter IDN labels keep.
    return not any(not label or len(label) > 63
                   or label.startswith("-")
                   or label.endswith("-")
                   or not all(ch.isalnum() or ch == "-"
                              for ch in label)
                   for label in labels)


def proxy_or_none(value: Any) -> Optional[str]:
    # Proxy URL judgement sole authority: proxy_value (proxy-check).
    from src.common.proxy_value import proxy_url_or_none

    return proxy_url_or_none(value)


def _finite_float(value: Any) -> Optional[float]:
    """Exact int/float as a finite float; a giant int (10**400)
    crashed float() with OverflowError instead of reading garbage
    (discovery-check d)."""
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 1024:
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def timeout_or_none(value: Any) -> Optional[float]:
    """Explicit finite timeout clamped 0.1..3600s; garbage/NaN/inf/
    bool read as *not configured* (None), never crash or hang."""
    number = _finite_float(value)
    if number is None:
        return None
    return max(TIMEOUT_LOW, min(number, TIMEOUT_HIGH))


def retries_or_default(value: Any, default: int = 3) -> int:
    if type(value) is not int:
        # Garbage default (999/"y") rode verbatim (h).
        return max(0, min(10, default)) if type(default) is int else 3
    return max(0, min(10, value))


capability_flag = true_bool  # sole authority (ci-other-cluster-a18)


def capability_count(value: Any, default: int, low: int,
                     high: int) -> int:
    # Exact ints only: evil subclass comparison hooks ran inside
    # the bound check, garbage bounds widened it (g).
    if type(value) is not int or type(low) is not int \
            or type(high) is not int or type(default) is not int \
            or low > high or value < low:
        return default if type(default) is int else 0
    return min(high, value)


def threshold_or_none(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    if value < 1:
        return None
    return min(value, 1000)


def health_key_or_empty(value: Any) -> str:
    # Minted composite prov:{name}:{model}@{base_url} / cfg:{id}
    # is the circuit identity; generic identity shape refuses
    # ::/URL segments, so judge segments (ci45).
    if type(value) is str and len(value) <= MAX_HEALTH_KEY:
        text = value.strip()
        if text.startswith("cfg:") and _single_line(
                text[4:], MAX_CREDENTIAL_REF, identity=True):
            return text
        if text.startswith("prov:"):
            rest = text[5:]
            name, sep, tail = rest.partition(":")
            model, at, base_url = tail.rpartition("@")
            if sep and at and _single_line(
                    name, MAX_NAME, identity=True) \
                    and _single_line(
                        model, MAX_MODEL, identity=True) \
                    and (not base_url or base_url_or_none(base_url)):
                return text
    return _single_line(value, MAX_HEALTH_KEY, identity=True)


def reason_or_unknown(value: Any) -> str:
    return _single_line(value, MAX_REASON) or "unknown"


def hints_or_empty(value: Any) -> Dict[str, bool]:
    keys = ("retryable", "should_compress",
            "should_rotate_credential", "should_fallback")
    out = {k: False for k in keys}
    if type(value) is not dict:
        return out
    # Wrapped/leet hint keys read the true hint (l); judgement
    # delegates the retention shadow-word authority.
    from src.common.retention_value import shadow_word

    by_shadow = {shadow_word(k): k for k in keys}
    for scanned, (key, item) in enumerate(value.items()):
        if scanned >= 100000:
            break
        if type(key) is str and item is True:
            canonical = by_shadow.get(shadow_word(key))
            if canonical:
                out[canonical] = True
    return out


def token_count_or_raise(value: Any, name: str) -> int:
    if type(value) is not int or value < 0 or value > 10**15:
        raise ValueError(f"{name} must be a non-negative integer")
    return value


def labels_or_derived(value: Any, derived: List[str]) -> List[str]:
    """Chain labels: a bare string is not a label list (never split
    per character); garbage/mismatch falls back to derived labels."""
    # Derived labels are judged too (h): a secret/container
    # derived entry rode verbatim on the fallback path.
    clean_derived = [_single_line(item, MAX_MODEL, identity=True)
                     for item in derived] \
        if type(derived) in (list, tuple) and len(derived) <= MAX_CHAIN \
        else []
    clean_derived = [item for item in clean_derived if item]
    if type(value) not in (list, tuple) \
            or type(derived) not in (list, tuple):
        return clean_derived
    if len(value) > MAX_CHAIN or len(derived) > MAX_CHAIN:
        return clean_derived
    labels = [_single_line(item, MAX_MODEL, identity=True)
              for item in value]
    if len(labels) != len(derived) or not all(labels):
        return clean_derived
    # Case-shadow labels are one label twice (j).
    folded = [label.casefold() for label in labels]
    if len(set(folded)) != len(folded):
        return clean_derived
    return labels


MAX_TIMESTAMP = 64
MAX_LATENCY_MS = 1_000_000_000_000.0


def provider_or_none(value: Any) -> Optional[str]:
    """Metric provider identity: real single-line text or None.

    Garbage is rejected by the caller, never renamed to a plausible
    provider (that would fabricate attribution) and never repr-ridden
    into storage/logs.
    """
    return _single_line(value, MAX_NAME, identity=True) or None


def timestamp_or_none(value: Any) -> Optional[str]:
    # Real past ISO timestamp only (h): "banana"/9999/bare-date
    # stored and read back as metric time.
    text = _single_line(value, MAX_TIMESTAMP)
    if not text or ("T" not in text and " " not in text):
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.year < 2000:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    if parsed > datetime.now(timezone.utc) + timedelta(seconds=300):
        return None
    return text


def latency_ms_or_none(value: Any) -> Optional[float]:
    """Finite non-negative latency; bool/string/container/NaN/inf
    read as invalid (NaN used to become SQL NULL and crash, inf and
    negative and text used to store and read back raw)."""
    number = _finite_float(value)
    if number is None or number < 0 or number > MAX_LATENCY_MS:
        return None
    return number + 0.0  # -0.0 is one zero (i)


def database_url_for_display(value: Any) -> str:
    """Database URL safe to echo in health/status: scheme + host/path
    only, never userinfo, query or fragment (they can carry secrets).
    Garbage reads as empty, never repr."""
    # Userinfo password is legitimate here and stripped below;
    # the secret-shape gate applies to the echoed path instead.
    text = _single_line(value, MAX_BASE_URL, allow_secret=True)
    if not text:
        return ""
    try:
        parsed = urllib.parse.urlparse(text)
    except ValueError:
        return ""
    if parsed.scheme not in (
            "postgres", "postgresql", "mysql", "mariadb", "sqlite",
            "redis", "rediss", "mongodb", "mongodb+srv"):
        return ""
    host = parsed.hostname or ""
    if host and not _host_ok(host):
        return ""
    try:
        port = parsed.port
    except ValueError:
        return ""
    if port == 0:
        return ""
    if port:
        host = f"{host}:{port}"
    path = parsed.path
    if _unsafe_text(path) or _secret_shaped(path):
        path = ""
    return urllib.parse.urlunparse(
        (parsed.scheme, host, path, "", "", ""))


MAX_TEXT = 512
MAX_KWARGS = 32
_SECRET_KEY_PARTS = ("key", "token", "secret", "password", "credential",
                     "auth", "bearer", "private", "csrf", "jwt",
                     "cookie", "session", "signature")


def text_or_default(value: Any, default: str = "") -> str:
    """Bounded single-line display text; garbage reads as default."""
    return _single_line(value, MAX_TEXT) \
        or _single_line(default, MAX_TEXT)


def price_or_none(value: Any) -> Optional[float]:
    """Finite non-negative per-1k price; tampered NaN/negative/
    container/bool reads as unpriced (None), never a fake cost."""
    number = _finite_float(value)
    if number is None or number < 0 or number > 1_000_000.0:
        return None
    return number + 0.0  # -0.0 is one zero (i)


def generation_or_zero(value: Any) -> int:
    if type(value) is not int or value < 0 or value > 10**15:
        return 0
    return value


_SECRET_KEY_COMPOUNDS = frozenset({
    "apikey", "accesstoken", "refreshtoken", "clientsecret",
    "privatekey", "sessiontoken", "authtoken", "bearertoken",
    "masterkey", "encryptionkey", "signingkey", "webhooksecret",
    "appsecret", "sharedsecret", "consumerkey", "consumersecret",
})


def _shadow_key(name: str) -> str:
    # Decoded/wrapped/leet key spellings ([author] / 4uthor
    # beside author) are one key identity (l); decoding
    # delegates to the catalog authority, leet folds
    # judgement-only.
    from src.common.catalog_value import decoded_squashed_key

    return decoded_squashed_key(
        name, str.maketrans({"4": "a", "3": "e", "0": "o",
                             "5": "s", "7": "t", "@": "a",
                             "$": "s"}))


def _secret_key(name: str) -> bool:
    """Secret-keyed field name (i): camelCase, dotted and
    compound spellings (apikey/accesstoken) are the same key;
    ordinary words (author) stay legitimate."""
    if _shadow_key(name) == "tokencount":
        return False
    # Synonym/leet plaintext fields (magic_link / p@ssword)
    # are the same secret key (l); judgement delegates the
    # privacy authority.
    from src.common.privacy_value import _is_plaintext_field

    if _is_plaintext_field(name):
        return True
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name)
    segments = [seg for seg in re.split(
        r"[^a-z0-9]+", spaced.lower()) if seg]
    if any(part in segments for part in _SECRET_KEY_PARTS) \
            or "passwd" in segments or "pwd" in segments:
        return True
    return "".join(segments) in _SECRET_KEY_COMPOUNDS


def judged_kwargs(value: Any) -> Dict[str, Any]:
    """ProviderConfig extra options: bounded plain scalars only.

    Secret-keyed entries and containers/unbounded text are dropped,
    never stored to ride into logs or headers downstream.
    """
    if type(value) is not dict:
        return {}
    out: Dict[str, Any] = {}
    seen = set()
    scanned = 0
    for key, item in value.items():
        scanned += 1
        if scanned > 100000 or len(out) >= MAX_KWARGS:
            # Dropped-entry floods hide true entries past a
            # narrow scan cap (l); wide scan, judged cap kept.
            break
        name = _single_line(key, MAX_NAME)
        if not name or _shadow_key(name) in seen:
            # Canonical duplicate keys: first wins, shadow
            # spelling never overwrites (h).
            continue
        if _secret_key(name):
            continue
        seen.add(_shadow_key(name))
        if item is None or type(item) is bool:
            out[name] = item
        elif type(item) is int:
            out[name] = max(-10**12, min(10**12, item))
        elif type(item) is float and math.isfinite(item) \
                and abs(item) <= 10**12:
            out[name] = item + 0.0
        elif type(item) is str:
            text = _single_line(item, MAX_TEXT)
            if text:
                out[name] = text
    return out


MAX_REGISTRY = 256
_TYPE_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")


def provider_type_or_none(value: Any) -> Optional[str]:
    """Factory provider-type/framework token (provider-check-e).

    Exact ``str`` only: an evil subclass ``__eq__`` hook must never
    run inside a registry lookup, and a container/huge/control name
    must never echo into an error or register as a provider.  The
    judged token is bounded and single-token, so echoing *it* in an
    unknown-type error is safe; garbage reads None and the caller
    raises a neutral error without the raw value.
    """
    if type(value) is not str or len(value) > 128:
        return None
    token = unicodedata.normalize("NFKC", value).strip().lower()
    if not _TYPE_RE.match(token):
        return None
    # Reserved/Windows/namespace types are a second identity (j).
    from src.common.path_value import _windows_alias_stem
    from src.common.principal_names import reserved_principal_identity

    from src.common.catalog_value import _leet_reserved_refused
    if token in _RESERVED_IDENTITIES \
            or reserved_principal_identity(token) \
            or _windows_alias_stem(token) \
            or _leet_reserved_refused(token):
        return None
    return token


def model_id_or_none(value: Any) -> Optional[str]:
    """Registry model id at the resolve boundary: exact bounded
    single-line text or None (container ids never reach the store)."""
    if type(value) is not str:
        return None
    return _single_line(value, MAX_CREDENTIAL_REF, identity=True) or None


MAX_MESSAGES = 10000
MAX_CONTENT_BLOCKS = 64
MAX_OUTPUT_TOKENS = 1_000_000


def request_model_or_default(value: Any, fallback: Any = None) -> str:
    """Per-request model override (provider-check-f).

    Exact ``str`` only: a container/evil-subclass kwargs model must
    never ride verbatim into an SDK/HTTP body, and a tampered
    instance model is re-judged the same way.  Garbage override
    falls back to the judged instance model, garbage fallback to
    ``"default"`` -- never a repr.
    """
    if type(value) is str:
        judged = _single_line(value, MAX_MODEL, identity=True)
        if judged:
            return judged
    if type(fallback) is str:
        judged = _single_line(fallback, MAX_MODEL, identity=True)
        if judged:
            return judged
    return "default"


def max_tokens_or_default(value: Any, default: int = 1000) -> int:
    """Output-token cap: exact int in range or the default.

    ``"false"``/container/bool/float caps used to ride verbatim to
    the SDK (or crash ``int()`` on the reasoning path)."""
    if type(value) is int and 1 <= value <= MAX_OUTPUT_TOKENS:
        return value
    # Garbage default (10**30) rode to the SDK (h).
    return default if type(default) is int \
        and 1 <= default <= MAX_OUTPUT_TOKENS else 1000


def anthropic_base_url_or_empty(value: Any) -> str:
    """Anthropic endpoint: judged base URL minus trailing ``/v1``.

    Container crashed ``.strip()``; credential/query/fragment and
    non-http(s) URLs rode verbatim into the SDK client.  Garbage
    reads empty (SDK default endpoint), never the raw value.
    """
    if type(value) is not str:
        return ""
    base = base_url_or_none(value.strip().rstrip("/"))
    if not base:
        return ""
    if base.endswith("/v1"):
        base = base[: -len("/v1")].rstrip("/")
    return base


def judged_chat_messages(
    value: Any,
    allowed_roles: Any,
    *,
    allow_block_content: bool = False,
) -> List[Dict[str, Any]]:
    """Chat message list shape (provider-check-f).

    A bare string is not a message list (never char-split), rows
    must be plain dicts with an exact allowed role and exact text
    content (or, where the vendor supports it, a bounded list of
    plain content blocks).  Extra keys never ride: a stray
    ``api_key`` field in a message row stays home.  Garbage rows
    drop, the list is capped, nothing is str()-ified.
    """
    if type(value) not in (list, tuple):
        return []
    # Exact containers only: an evil set subclass iteration hook
    # ran inside the role judgement (i).
    roles = {role for role in allowed_roles if type(role) is str} \
        if type(allowed_roles) in (list, tuple, set, frozenset) \
        and len(allowed_roles) <= 64 else set()
    # Wrapped/leet role spellings read the true role (l);
    # judgement delegates the retention shadow-word authority.
    from src.common.retention_value import shadow_word

    by_shadow = {shadow_word(role): role for role in roles}
    out: List[Dict[str, Any]] = []
    for row in value[:MAX_MESSAGES]:
        if type(row) is not dict:
            continue
        role = row.get("role")
        if type(role) is not str:
            continue
        if role not in roles:
            role = by_shadow.get(shadow_word(role))
            if role is None:
                continue
        content = row.get("content", "")
        if type(content) is str:
            out.append({"role": role, "content": content})
        elif allow_block_content is True and type(content) in (list, tuple) \
                and 0 < len(content) <= MAX_CONTENT_BLOCKS \
                and all(type(block) is dict for block in content):
            blocks = [_judged_block(block) for block in content]
            if all(block is not None for block in blocks):
                out.append({"role": role, "content": blocks})
    return out


def _judged_block(block: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Content block plain copy (provider-check-g): secret-keyed
    fields and secret/unsafe/unbounded values never ride upstream;
    nested containers drop the block fail-closed."""
    if len(block) > 32:
        return None
    out: Dict[str, Any] = {}
    seen = set()
    for key, item in block.items():
        # Secret-keyed fields drop, never sink the whole block
        # (ci93): leet spellings (p@ssword) fail _single_line, so
        # judge the raw key before the name shape.
        if type(key) is str and _secret_key(key):
            continue
        name = _single_line(key, MAX_NAME)
        if not name:
            return None
        if _secret_key(name) or _shadow_key(name) in seen:
            continue
        seen.add(_shadow_key(name))
        if item is None or type(item) is bool:
            out[name] = item
        elif type(item) is int and abs(item) <= 10**15:
            out[name] = item
        elif type(item) is float and math.isfinite(item):
            out[name] = item + 0.0
        elif type(item) is str:
            if len(item) > 1_000_000 or _unsafe_text(item) \
                    or _secret_shaped(item):
                return None
            out[name] = item
        else:
            return None
    return out


def capabilities_or_empty(value: Any) -> Dict[str, Any]:
    """Class-level capabilities mapping: plain dict or empty.

    A tampered ``_CAPABILITIES`` list crashed ``**`` unpacking at
    construction; values inside are judged by
    ``ProviderCapabilities`` itself."""
    if type(value) is not dict:
        return {}
    # Bounded plain copy: shallow alias let callers mutate the
    # class-level nested mapping back (g).
    out: Dict[str, Any] = {}
    seen = set()
    # Garbage floods wiped the whole mapping past 256 rows (l);
    # wide scan, judged entries capped at 256.
    for scanned, (key, item) in enumerate(value.items()):
        if scanned >= 100000 or len(out) >= 256:
            break
        name = _single_line(key, MAX_NAME)
        if not name or _shadow_key(name) in seen or _secret_key(name):
            continue
        seen.add(_shadow_key(name))
        if item is None or type(item) is bool:
            out[name] = item
        elif type(item) is int:
            out[name] = max(-10**12, min(10**12, item))
        elif type(item) is float and math.isfinite(item) \
                and abs(item) <= 10**12:
            out[name] = item + 0.0
        elif type(item) is str:
            text = _single_line(item, MAX_TEXT)
            if text:
                out[name] = text
        elif type(item) in (list, tuple) and len(item) <= 256:
            entries = [_single_line(entry, MAX_TEXT) for entry in item]
            if all(entries):
                out[name] = entries
    return out
