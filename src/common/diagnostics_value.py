"""Diagnostics bundle shape judgement sole authority
(diagnostics-check 20261227, diagnostics-check-b 20261228:
labelled/space-token/bidi text, namespace/labelled member and
URL path segments, shadow duplicate keys, garbage-prefix scan
budgets, hardlink containment escape).

Residual diagnostics surfaces took tampered shapes straight
through: a symlinked ``*.log`` pointing outside the log dir
was read into both bundles, tail reads loaded whole (possibly
gigabyte) logs, URL sanitising kept credential query/fragment
and crashed on containers/bad ports, bare-string ports split
per character and garbage ports crashed/repr-probed, gateway
health/readiness/selfcheck/summary/retention payloads crashed
or rode container/secret shapes (``ok="false"`` read pass),
bundle filenames could traverse, blocked/omitted garbage
crashed, and SBOM/about shapes crashed or disclosed absolute
paths on ``is_root="false"``. Judgement here accepts exact
bounded shapes only; garbage fails closed, nothing echoes.
Secret-shape detection delegates to the redaction authority,
port judgement to desktop_value.
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES, CONCRETE_PATH_TYPE_NAMES

from src.common.policy_value import EMPTY_DOT_SEGMENTS

import math
import os
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from urllib.parse import unquote, urlsplit, urlunsplit

_TEXT_MAX = 512
_NAME_MAX = 128
_COUNT_MAX = 1_000_000
_STAMP_RE = re.compile(r"\d{8}-\d{6}")
_MEMBER_RE = re.compile(r"[A-Za-z0-9._\-/]{1,128}")


def _labelled_or_second_identity(value: str) -> bool:
    """Labelled PII / space-token identity (diagnostics-b).

    ``my pin is 1234`` / ``teacher account:alice`` / ``team
    nu11`` / glued magic-link rode model/env/about text while
    other faces already refused them; judgement delegates to
    the mascot authority, prose (``bank account explained`` /
    ``token count 5`` / ``password manager notes``) keeps.
    Bidi/format characters pose as a second spelling."""
    if any(unicodedata.category(ch) == "Cf" for ch in value):
        return True
    from src.common.mascot_value import (
        _labelled_bad_text, _space_token_identity_refused)

    return _labelled_bad_text(value) \
        or _space_token_identity_refused(value)


def judged_text(value: Any, limit: int = _TEXT_MAX) -> Optional[str]:
    """Exact bounded text, no controls/secret shape; else None."""
    if type(limit) is not int:
        return None
    if type(value) is not str or len(value) > limit:
        return None
    if any((ord(ch) < 0x20 and ch not in "\n\t") or ord(ch) == 0x7F
           for ch in value):
        return None
    from src.common.redaction import contains_secret

    if value and (contains_secret(value)
                  or _labelled_or_second_identity(value)):
        return None
    return value


def judged_count(value: Any, cap: int = _COUNT_MAX) -> int:
    """Exact non-negative bounded count; garbage reads 0."""
    if type(value) is int and type(cap) is int and 0 <= value <= cap:
        return value
    return 0


def judged_disk_status(free: Any, no_space: Any,
                       min_free: Any) -> tuple:
    """Disk-space check category; unknown never folds into clear.

    Layering learned from dsh-purge patch-state/selfcheck (MIT,
    Copyright (c) 2026 小杨): unreadable/unlocated is its own
    category and a failed status read must not collapse into
    "all passed".  Before this, an unknown ``data_free_bytes``
    (collector failure reads None, tampered/legacy bundles carry
    str/negative/bool) read clear "剩余空间充足", and ``True``
    read detected at 0 MB.  Only an exact non-negative int is a
    reading; a proven no-space write failure is detected even
    when the reading is unknown; garbage flags fabricate
    nothing.  Returns ``(status, shown_mb_or_None)`` with
    status in detected/clear/inconclusive.
    """
    reading = free if type(free) is int and free >= 0 else None
    floor = min_free if type(min_free) is int and min_free > 0 else None
    shown = reading // (1024 * 1024) if reading is not None else None
    if no_space is True:
        return ("detected", shown)
    if reading is None or floor is None:
        return ("inconclusive", None)
    if reading < floor:
        return ("detected", shown)
    return ("clear", shown)


def clean_scalar(value: Any) -> Any:
    """Exact scalar only; containers/secret shapes read None."""
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 15 else None
    if type(value) is float:
        return value + 0.0 if math.isfinite(value) else None
    return judged_text(value)


def safe_mapping(payload: Any, allowed: Any, *,
                 bool_fields: Any = (),
                 int_fields: Any = ()) -> dict:
    """Whitelisted exact-scalar mapping; garbage reads {}.

    Bare-string ``allowed`` never splits per character, bool
    fields only read exact True, int fields exact counts, and
    container/secret values never ride out."""
    if type(payload) is not dict or len(payload) > 4096:
        return {}
    if type(allowed) not in (list, tuple):
        return {}
    from src.common.policy_value import exact_str_items
    bools = set(exact_str_items(bool_fields)) \
        if type(bool_fields) in (list, tuple) else set()
    ints = set(exact_str_items(int_fields)) \
        if type(int_fields) in (list, tuple) else set()
    # Shadow duplicate keys (diagnostics-b): ``ok`` beside
    # ``0k``/``【ok】`` with a different value is a second
    # dataset posing beside the exact field; conflict reads
    # neutral, an agreeing duplicate keeps the exact value.
    from src.common.retention_value import shadow_word

    shadow: dict = {}
    for payload_key in payload:
        if type(payload_key) is str:
            shadow.setdefault(shadow_word(payload_key),
                              []).append(payload_key)
    out: dict = {}
    for key in allowed:
        if type(key) is not str or key not in payload:
            continue
        value = payload[key]
        conflict = any(
            other != key
            and (type(payload[other]) is not type(value)
                 or payload[other] != value)
            for other in shadow.get(shadow_word(key), ()))
        if conflict:
            out[key] = False if key in bools else \
                0 if key in ints else None
        elif key in bools:
            out[key] = value is True
        elif key in ints:
            out[key] = judged_count(value)
        else:
            out[key] = clean_scalar(value)
    return out


def judged_ports(value: Any, cap: int = 64) -> list:
    """Exact port list (desktop_value authority), deduped.

    Bare strings never split; garbage entries drop."""
    from src.common.desktop_value import judged_port

    if type(value) not in (list, tuple):
        return []
    out: list = []
    # Cheap garbage does not eat the scan budget (diagnostics-b):
    # 256 junk entries hid the true port behind the old slice.
    for item in value[:4096]:
        port = judged_port(item)
        if port is not None and port not in out:
            out.append(port)
            if len(out) >= cap:
                break
    return out


def _namespace_segment(segment: str) -> bool:
    """Namespace stem segment/head (diagnostics-b).

    ``tenant/alice`` and ``account:alice`` path/member segments
    pose beside the bare identity; stems delegate to the
    mascot synonym-namespace authority."""
    from src.common.mascot_value import _SYNONYM_NAMESPACE_STEMS
    from src.common.retention_value import _LEET_WORD

    head = segment.split(":", 1)[0].strip("[]()«»").casefold()
    folded = head.translate(_LEET_WORD)
    return head in _SYNONYM_NAMESPACE_STEMS \
        or folded in _SYNONYM_NAMESPACE_STEMS \
        or folded.replace("l", "i", 1) in _SYNONYM_NAMESPACE_STEMS


def _segment_refused(segment: str, *, first: bool = False,
                     more: bool = False) -> bool:
    if not segment:
        return False
    if ":" in segment and _namespace_segment(segment):
        return True
    if first and more and _namespace_segment(segment):
        return True
    stem = segment.rsplit(".", 1)[0]
    # Reserved stem (ci-cluster-backend-a4): ``nu11.txt`` /
    # ``global_legacy.txt`` rode as member names beside the
    # identity faces that refuse the bare reserved spelling;
    # shadow word delegates to retention, exact reserved and
    # leet respellings both refuse as a filename stem.
    from src.common.principal_names import (
        RESERVED_PRINCIPAL_IDENTITIES)
    from src.common.retention_value import shadow_word
    if shadow_word(stem) in {
            shadow_word(word)
            for word in RESERVED_PRINCIPAL_IDENTITIES}:
        return True
    from src.common.catalog_value import _leet_reserved_refused
    if _leet_reserved_refused(stem):
        return True
    return judged_text(segment, _NAME_MAX) is None \
        or judged_text(stem, _NAME_MAX) is None


def sanitize_url(value: Any) -> Optional[str]:
    """http(s) URL without userinfo/query/fragment; else None."""
    if value is None:
        return None
    if type(value) is not str or not value or len(value) > 2048:
        return None
    if any(ord(ch) <= 0x20 or ord(ch) == 0x7F or ch == "\\"
           or unicodedata.category(ch) == "Cf" for ch in value):
        return None
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in HTTP_SCHEMES or not parts.hostname:
        return None
    host = parts.hostname
    # Empty DNS labels (``example.com..``) are a second spelling
    # of the bare host; one trailing dot keeps.
    labels = host.split(".")
    if any(not label for label in labels[:-1]) \
            or (len(labels) > 1 and not labels[-1]
                and not labels[-2]):
        return None
    path = parts.path if len(parts.path) <= 512 else ""
    if path:
        # Labelled/namespace path segments (diagnostics-b),
        # percent-decoded spellings judged the same.
        decoded = path
        for _ in range(3):
            nxt = unquote(decoded)
            if nxt == decoded:
                break
            decoded = nxt
        segments = [seg for seg in decoded.split("/") if seg]
        for index, segment in enumerate(segments):
            if _segment_refused(
                    segment, first=index == 0,
                    more=len(segments) > 1):
                return None
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    netloc = f"{host}:{port}" if port else host
    return urlunsplit((parts.scheme, netloc, path, "", ""))


def contained_file(path: Any, base: Any) -> Optional[Path]:
    """Regular file whose resolved path stays inside ``base``.

    Symlinks escaping the base (log/license dirs) read None;
    in-tree symlinks and the base itself being a symlink keep
    working."""
    if not isinstance(path, Path) or not isinstance(base, Path):
        return None
    try:
        resolved = path.resolve()
        root = base.resolve()
        if not resolved.is_file():
            return None
        # A hardlink inside the base to a file outside it
        # (diagnostics-b) escapes containment by inode, not
        # by path; multi-link files fail closed.
        if getattr(resolved.stat(), "st_nlink", 1) != 1:
            return None
        if resolved != root and root not in resolved.parents:
            return None
    except OSError:
        return None
    return resolved


def tail_bytes(path: Path, max_bytes: int) -> bytes:
    """Read only the last ``max_bytes``; never the whole file."""
    if type(max_bytes) is not int or max_bytes < 0:
        return b""
    with open(path, "rb") as handle:
        handle.seek(0, os.SEEK_END)
        size = handle.tell()
        handle.seek(max(0, size - max_bytes))
        return handle.read(min(max_bytes, size))


def bounded_read_text(path: Path, max_bytes: int) -> str:
    """Bounded local text read; oversize truncates, never OOM."""
    if type(max_bytes) is not int or max_bytes < 0:
        return ""
    with open(path, "rb") as handle:
        data = handle.read(min(max_bytes, os.fstat(handle.fileno()).st_size))
    return data.decode("utf-8", "replace")


def judged_stamp(value: Any) -> str:
    """Exact datetime stamp; garbage reads the current stamp."""
    if type(value) is datetime:
        try:
            stamp = value.strftime("%Y%m%d-%H%M%S")
        except Exception:
            stamp = ""  # broken tzinfo hooks read garbage (a27)
        if _STAMP_RE.fullmatch(stamp):
            return stamp
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def judged_member_name(value: Any) -> Optional[str]:
    """Bounded bundle member name, no traversal/secret shape.

    Namespace/labelled segments (``tenant/alice.txt`` /
    ``nu11.txt`` / glued magic-link) and empty/dot segments
    (``a//b`` / ``docs/./a`` / trailing slash) are second
    spellings beside the bare member (diagnostics-b)."""
    if type(value) is not str or not _MEMBER_RE.fullmatch(value):
        return None
    segments = value.split("/")
    if any(segment in EMPTY_DOT_SEGMENTS for segment in segments):
        return None
    for index, segment in enumerate(segments):
        if _segment_refused(segment, first=index == 0,
                            more=len(segments) > 1):
            return None
    from src.common.redaction import contains_secret

    if contains_secret(value):
        return None
    return value


def clean_hits(value: Any) -> dict:
    """Exact ``{label: count}`` hits; garbage entries drop.

    Shadow duplicate labels keep the first spelling only and
    cheap garbage does not eat the scan budget
    (diagnostics-b)."""
    if type(value) is not dict:
        return {}
    from src.common.retention_value import shadow_word

    out: dict = {}
    seen: set = set()
    for label, count in list(value.items())[:4096]:
        if len(out) >= 64:
            break
        name = judged_text(label, _NAME_MAX)
        judged = judged_count(count)
        if name and judged and shadow_word(name) not in seen:
            seen.add(shadow_word(name))
            out[name] = judged
    return out


def clean_omitted(value: Any, cap: int = 128) -> tuple:
    """Exact omitted-member rows with recomputed totals.

    Shadow row keys are a second dataset and refuse the row,
    duplicate names keep the first row, and cheap garbage
    does not eat the scan budget (diagnostics-b)."""
    if type(value) not in (list, tuple):
        return ()
    from src.common.retention_value import shadow_word

    out: list = []
    seen: set = set()
    for item in value[:10000]:
        if len(out) >= cap:
            break
        if type(item) is not dict:
            continue
        if any(type(key) is str and key not in ("name", "hits",
                                                "total")
               and shadow_word(key) in ("name", "hits", "total")
               for key in item):
            continue
        name = judged_member_name(item.get("name"))
        if name is None or name in seen:
            continue
        seen.add(name)
        hits = clean_hits(item.get("hits"))
        out.append({"name": name, "hits": hits,
                    "total": sum(hits.values())})
    return tuple(out)


def judged_path_input(value: Any, *, allow_none: bool = True) \
        -> Optional[Path]:
    """Exact str/Path input; containers/evil read None.

    ``allow_none`` distinguishes "not given" (None) from a
    garbage value the caller must refuse."""
    if value is None:
        return None
    if type(value) is str or (type(value).__module__ == "pathlib" and type(value).__name__ in CONCRETE_PATH_TYPE_NAMES):
        try:
            text = os.fspath(value)
        except (TypeError, ValueError):
            return None
        if type(text) is not str or not text or len(text) > 4096 \
                or any(ord(ch) < 0x20 or ord(ch) == 0x7F
                       for ch in text):
            return None
        return Path(text)
    return None
