"""Cache shape judgement sole authority (cache-check 2026-12-27).

Residual cache surfaces after cache-sweep/cache-sweep2 (invalidation
and bounded adapter caches), ttl-check (TTL shapes) and clock-check
(BoundedTtlDict stamps). Probes before fix: LRU ``max_size``
bool/float/huge accepted and string crashed; unhashable/container
keys crashed reads; BatchCache bare-string keys iterated characters;
entry/stats garbage rode through and crashed rate/touch math;
disk bad-UTF8/directory-as-file crashed get/cleanup and errors
echoed keys; redis corrupt payload crashed get, ``"false"``
exists/delete read True and ``clear()`` deleted per character of a
string key list; unknown tier echoed the garbage value.

Shape only: a cache key is text, a size/count is a true bounded
int (bool is never a count), tags are a list of text, a redis flag
is True or a positive count, a redis key list is a real sequence of
text/bytes keys. Garbage never rides into errors or stats.
"""
from __future__ import annotations
from src.common.policy_value import int_in_range_or_none, DOT_SEGMENTS, CONCRETE_PATH_TYPE_NAMES, CONTROL_FORMAT_SURROGATE_CATEGORIES
from src.common.policy_value import EMPTY_OR_ROOT_URL_PATHS
from src.common.policy_value import CONTROL_SURROGATE_CATEGORIES

import math
import os
import unicodedata
from typing import Any, List, Optional

from .limit_value import bounded_limit
from .redaction import contains_secret

MAX_CACHE_KEY_LEN = 4096
MAX_CACHE_TAGS = 1000
MAX_CACHE_TAG_LEN = 256
MAX_BATCH_KEYS = 10000
MAX_CACHE_TIMESTAMP = 4102444800.0  # 2100-01-01 UTC
MAX_CACHE_BLOB_BYTES = 16 * 1024 * 1024


_SECRET_HINTS = ("sk-", "ghp_", "gho_", "github_pat_", "AKIA", "xoxb-",
                 "xoxp-", "Bearer ", "-----BEGIN", "AIza", "glpat-")


def _text_ok(value: Any, max_len: int) -> bool:
    # redis-check-b: empty/padded/PUA/leading-mark/fullwidth and
    # percent-encoded spellings were second keys/prefixes beside
    # the bare one; an empty prefix made clear() delete every
    # tenant's keys. Shadow/split-secret/encoded judgement
    # delegates to the org/grant authorities, no second table.
    if type(value) is not str or not value or len(value) > max_len:
        return False
    if value != value.strip():
        return False
    if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
           for ch in value):
        return False
    from .grant_value import _encoded_shadow
    from .org_value import _shadow_text, _split_secret

    if _shadow_text(value) \
            or ("%" in value and _encoded_shadow(value)):
        return False
    # Fullwidth/ligature spelling of an ASCII key is a second
    # visual identity (cafe/Chinese keep: NFKC leaves them).
    if any(unicodedata.normalize("NFKC", ch) != ch
           and unicodedata.normalize("NFKC", ch).isascii()
           for ch in value):
        return False
    # Cheap prefilter: full secret scan per hot-path key is
    # catastrophic (20k ops regression). Only secret-shaped
    # candidates (known prefix or long opaque token) are scanned;
    # the split spelling (``s.k-<token>``) judges in the same
    # branch, it evaded the exact scan into the keyspace.
    if len(value) >= 32 or any(h in value for h in _SECRET_HINTS):
        return not contains_secret(value) and not _split_secret(value)
    return True


#: Hard ceiling for in-memory cache entries (host is small; a huge
#: cap is the unbounded growth the cap exists to prevent).
MAX_CACHE_ENTRIES = 1_000_000
#: Counter ceiling: beyond this a count is garbage, not usage.
MAX_CACHE_COUNT = 10 ** 12


def cache_key_or_none(value: Any) -> Optional[str]:
    """Exact bounded cache key or None.

    cache-check-b: str subclasses impersonated other keys via
    __eq__/__hash__, secret-shaped keys rode into order/disk/redis
    surfaces, and surrogate keys crashed disk hashing.
    """
    return value if _text_ok(value, MAX_CACHE_KEY_LEN) else None


def cache_key_or_raise(value: Any) -> str:
    key = cache_key_or_none(value)
    if key is None:
        raise ValueError("cache key must be text")
    return key


def cache_max_size(value: Any) -> int:
    """Judged entry cap in [0, MAX_CACHE_ENTRIES] or ValueError.

    Zero keeps its shipped meaning (constructs, put rejects);
    bool/float/string/huge/negative are never a cap.
    """
    if type(value) is not int:
        raise ValueError("max_size must be a bounded integer")
    judged = bounded_limit(value, low=0, high=MAX_CACHE_ENTRIES)
    if judged is None:
        raise ValueError("max_size must be a bounded integer")
    return judged


def cache_count_or_none(value: Any) -> Optional[int]:
    """Non-negative true-int counter or None."""
    return int_in_range_or_none(value, 0, MAX_CACHE_COUNT)


def cache_count_or_raise(value: Any, name: str) -> int:
    judged = cache_count_or_none(value)
    if judged is None:
        raise ValueError(f"{name} must be a non-negative integer")
    return judged


def cache_timestamp_or_none(value: Any) -> Optional[float]:
    """Finite non-negative epoch seconds or None."""
    if type(value) not in (int, float):
        return None
    # redis-check-b: giant int crashed float(); judge range
    # before converting, -0.0 normalises to positive zero.
    if value < 0 or value > MAX_CACHE_TIMESTAMP:
        return None
    parsed = float(value)
    if not math.isfinite(parsed):
        return None
    return parsed + 0.0


def cache_tags_or_none(value: Any) -> Optional[List[str]]:
    """List of text tags or None (a bare string is not a tag list)."""
    if type(value) not in (list, tuple) or len(value) > MAX_CACHE_TAGS:
        return None
    from src.common.tag_value import tag_or_none
    out: List[str] = []
    for tag in value:
        judged = tag_or_none(tag, MAX_CACHE_TAG_LEN)
        if judged is None:
            return None
        if judged not in out:
            out.append(judged)
    return out


def cache_dir_or_raise(value: Any) -> str:
    """Filesystem directory path text or ValueError (no echo)."""
    if type(value) is str and value and len(value) <= 4096 \
            and not any(unicodedata.category(ch) in CONTROL_SURROGATE_CATEGORIES
                        for ch in value):
        return value
    # Exact pathlib paths only; PathLike hooks never run.
    if type(value).__module__ == "pathlib" \
            and type(value).__name__ in CONCRETE_PATH_TYPE_NAMES:
        text = os.fspath(value)
        if type(text) is str and text and len(text) <= 4096:
            return text
    raise ValueError("cache directory must be a path")


def batch_keys_or_raise(value: Any) -> List[str]:
    """Real sequence of text keys; a bare string is not a key list."""
    if type(value) not in (list, tuple) or len(value) > MAX_BATCH_KEYS:
        raise ValueError("keys must be a list of text cache keys")
    return [cache_key_or_raise(key) for key in value]


def redis_flag(value: Any) -> bool:
    """Redis exists/delete reply: True or positive count only.

    ``"false"``/containers/None read False, never truthy-True.
    """
    if value is True:
        return True
    count = cache_count_or_none(value)
    return count is not None and count > 0


def redis_keys_or_empty(value: Any) -> List[Any]:
    """Real sequence of text/bytes keys, else empty.

    A bare string is one pattern, not a key list: deleting it per
    character is the failure this prevents.
    """
    if type(value) not in (list, tuple, set, frozenset):
        return []
    # redis-check-b: garbage bytes (NUL/secret/non-UTF8) rode
    # into delete() unjudged, and the str/bytes spellings of one
    # key counted/deleted twice. Bytes judge as their text;
    # first spelling wins, one entry per key.
    out = []
    seen = set()
    for key in value:
        if len(out) >= MAX_BATCH_KEYS:
            break
        if type(key) is bytes:
            if len(key) > MAX_CACHE_KEY_LEN + 256:
                continue
            try:
                text = key.decode("utf-8")
            except UnicodeDecodeError:
                continue
        elif type(key) is str:
            text = key
        else:
            continue
        if not _text_ok(text, MAX_CACHE_KEY_LEN + 256) \
                or text in seen:
            continue
        seen.add(text)
        out.append(key)
    return out


def cache_prefix_or_raise(value: Any) -> str:
    """Exact bounded redis prefix; secret/bidi prefixes never ride.

    redis-check-b: an empty prefix made clear()/stats span the
    whole keyspace (every tenant deleted/counted), and a
    boundaryless prefix (``app``) spanned ``apple:``/``app2:``.
    A prefix is a namespace: non-empty, ending in a separator
    (``jarvis:cache:``/``p:``/``cache-``; glob chars stay literal
    via redis_glob_literal, ``jarvis:*`` keeps).
    """
    if not _text_ok(value, 256) or value[-1].isalnum():
        raise ValueError("redis cache prefix must be bounded text")
    return value


def cache_tier_or_none(value: Any) -> Optional[str]:
    if type(value) is str and value in ("memory", "redis", "disk"):
        return value
    return None


def redis_url_or_none(value: Any) -> Optional[str]:
    """Exact bounded redis/rediss/unix URL, or None.

    redis-check: garbage/file URLs rode to ``from_url`` and the
    connect error echoed the full DSN (password included). Shape
    only -- a password in userinfo is the caller's credential and
    stays; it just never rides back out (see redacted_redis_url).
    """
    if type(value) is not str or not value or len(value) > 4096:
        return None
    if any(ch.isspace() or unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
           for ch in value):
        return None
    # redis-check-b: query/fragment rode to from_url (a query
    # password/socket_timeout overrides the judged config), the
    # db path was any text (``/abc``/``/-1``/``/0/extra``), and
    # underscore/trailing-dot/hex/encoded/uppercase hosts were
    # second spellings of one server. Canonical shapes only.
    if "?" in value or "#" in value:
        return None
    from urllib.parse import urlsplit

    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        return None
    if not value.startswith(parts.scheme + "://"):
        return None
    if parts.scheme in ("redis", "rediss"):
        host = parts.hostname
        # urlsplit lowercases hostname: judge the raw netloc
        # host spelling, uppercase is a second spelling.
        raw_host = parts.netloc.rsplit("@", 1)[-1]
        raw_host = raw_host[1:].split("]", 1)[0] \
            if raw_host.startswith("[") \
            else raw_host.rsplit(":", 1)[0]
        if not host or raw_host != host or "%" in host:
            return None
        if port is not None and not (0 < port <= 65535):
            return None
        if parts.path not in EMPTY_OR_ROOT_URL_PATHS:
            db = parts.path[1:]
            if not db.isascii() or not db.isdigit() \
                    or (len(db) > 1 and db.startswith("0")) \
                    or int(db) > 1023:
                return None
        import ipaddress

        try:
            ipaddress.ip_address(host)
            return value
        except ValueError:
            pass
        # Numeric/hex single labels and dotted-numeric forms are
        # inet_aton spellings of an IP, never a DNS name.
        if all(ch in "0123456789." for ch in host) \
                or host.startswith("0x"):
            return None
        from .admin_value import egress_hostname_shape_ok

        return value if egress_hostname_shape_ok(host) else None
    if parts.scheme == "unix":
        path = parts.path
        if parts.netloc or not path.startswith("/") or path == "/" \
                or path.endswith("/") or "%" in path \
                or "//" in path \
                or any(seg in DOT_SEGMENTS for seg in path.split("/")):
            return None
        return value
    return None


def redacted_redis_url(value: Any) -> str:
    """Redis URL safe for logs/errors: all userinfo/query stripped.

    The old local redactor kept the username, so a secret-shaped
    username (or a bare secret with no scheme) rode verbatim.
    """
    url = redis_url_or_none(value)
    if url is None:
        return "<none>"
    from urllib.parse import urlsplit

    parts = urlsplit(url)
    if parts.scheme == "unix":
        return "unix://***"
    host = parts.hostname or ""
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    try:
        port = parts.port
    except ValueError:
        port = None
    netloc = host + (f":{port}" if port else "")
    if "@" in parts.netloc:
        netloc = "***@" + netloc
    path = parts.path if parts.path and len(parts.path) <= 64 else ""
    return f"{parts.scheme}://{netloc}{path}"


def redis_glob_literal(text: str) -> str:
    """Escape redis glob metacharacters so a prefix matches literally.

    A prefix containing ``*``/``?``/``[...]`` widened KEYS/SCAN to
    other tenants' keys (stats counted them; clear was saved only
    by its literal re-filter).  Exact text only (glob-check-d):
    evil subclasses/garbage raise instead of riding hooks.
    """
    if type(text) is not str:
        raise TypeError(f"redis glob literal must be str, got {type(text).__name__}")
    return "".join("\\" + ch if ch in "*?[]\\" else ch for ch in text)


def redis_ping_ok(value: Any) -> bool:
    """PING reply: True or PONG only; ``"false"`` never connects."""
    return value is True or value == b"PONG" or value == "PONG" \
        if type(value) in (bool, bytes, str) else False
