"""Diagnostics bundle shape judgement sole authority
(diagnostics-check 20261227).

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

import math
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlsplit, urlunsplit

_TEXT_MAX = 512
_NAME_MAX = 128
_COUNT_MAX = 1_000_000
_STAMP_RE = re.compile(r"\d{8}-\d{6}")
_MEMBER_RE = re.compile(r"[A-Za-z0-9._\-/]{1,128}")


def judged_text(value: Any, limit: int = _TEXT_MAX) -> Optional[str]:
    """Exact bounded text, no controls/secret shape; else None."""
    if type(value) is not str or len(value) > limit:
        return None
    if any((ord(ch) < 0x20 and ch not in "\n\t") or ord(ch) == 0x7F
           for ch in value):
        return None
    from src.common.redaction import contains_secret

    if value and contains_secret(value):
        return None
    return value


def judged_count(value: Any, cap: int = _COUNT_MAX) -> int:
    """Exact non-negative bounded count; garbage reads 0."""
    if type(value) is int and 0 <= value <= cap:
        return value
    return 0


def clean_scalar(value: Any) -> Any:
    """Exact scalar only; containers/secret shapes read None."""
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 15 else None
    if type(value) is float:
        return value if math.isfinite(value) else None
    return judged_text(value)


def safe_mapping(payload: Any, allowed: Any, *,
                 bool_fields: Any = (),
                 int_fields: Any = ()) -> dict:
    """Whitelisted exact-scalar mapping; garbage reads {}.

    Bare-string ``allowed`` never splits per character, bool
    fields only read exact True, int fields exact counts, and
    container/secret values never ride out."""
    if type(payload) is not dict:
        return {}
    if type(allowed) not in (list, tuple):
        return {}
    bools = set(bool_fields) if type(bool_fields) in (list, tuple) \
        else set()
    ints = set(int_fields) if type(int_fields) in (list, tuple) \
        else set()
    out: dict = {}
    for key in allowed:
        if type(key) is not str or key not in payload:
            continue
        value = payload[key]
        if key in bools:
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
    for item in value[:cap * 4]:
        port = judged_port(item)
        if port is not None and port not in out:
            out.append(port)
            if len(out) >= cap:
                break
    return out


def sanitize_url(value: Any) -> Optional[str]:
    """http(s) URL without userinfo/query/fragment; else None."""
    if value is None:
        return None
    if type(value) is not str or not value or len(value) > 2048:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    host = parts.hostname
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    netloc = f"{host}:{port}" if port else host
    path = parts.path if len(parts.path) <= 512 else ""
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
        if resolved != root and root not in resolved.parents:
            return None
    except OSError:
        return None
    return resolved


def tail_bytes(path: Path, max_bytes: int) -> bytes:
    """Read only the last ``max_bytes``; never the whole file."""
    with open(path, "rb") as handle:
        handle.seek(0, os.SEEK_END)
        size = handle.tell()
        handle.seek(max(0, size - max_bytes))
        return handle.read(max_bytes)


def bounded_read_text(path: Path, max_bytes: int) -> str:
    """Bounded local text read; oversize truncates, never OOM."""
    with open(path, "rb") as handle:
        data = handle.read(max_bytes)
    return data.decode("utf-8", "replace")


def judged_stamp(value: Any) -> str:
    """Exact datetime stamp; garbage reads the current stamp."""
    if type(value) is datetime:
        stamp = value.strftime("%Y%m%d-%H%M%S")
        if _STAMP_RE.fullmatch(stamp):
            return stamp
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def judged_member_name(value: Any) -> Optional[str]:
    """Bounded bundle member name, no traversal/secret shape."""
    if type(value) is not str or not _MEMBER_RE.fullmatch(value):
        return None
    if ".." in value.split("/") or value.startswith("/"):
        return None
    from src.common.redaction import contains_secret

    if contains_secret(value):
        return None
    return value


def clean_hits(value: Any) -> dict:
    """Exact ``{label: count}`` hits; garbage entries drop."""
    if type(value) is not dict:
        return {}
    out: dict = {}
    for label, count in list(value.items())[:64]:
        name = judged_text(label, _NAME_MAX)
        judged = judged_count(count)
        if name and judged:
            out[name] = judged
    return out


def clean_omitted(value: Any, cap: int = 128) -> tuple:
    """Exact omitted-member rows with recomputed totals."""
    if type(value) not in (list, tuple):
        return ()
    out: list = []
    for item in value[:cap]:
        if type(item) is not dict:
            continue
        name = judged_member_name(item.get("name"))
        if name is None:
            continue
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
    if isinstance(value, (str, os.PathLike)):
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
