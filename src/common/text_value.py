"""Text shape judgement sole authority (text-check 20261227).

Residual text surfaces trusted tampered shapes: the knowledge
file-type caller in ``ai/knowledge/text.py`` stringified verdict
backfill (a container action/mime rode its repr, secret included,
into responses; non-mapping verdicts crashed; ``supported_types``
split a bare string into single letters and rode garbage items),
``suffix_of`` crashed raw on garbage filenames and accepted
unbounded/control filenames, ``extract_content`` crashed on a
container description/path, indexed a 100k description verbatim,
passed ``allow_low_quality="false"`` through as truthy, trusted a
garbage delegated result (container text/title, ``page_count=
"false"``, secret metadata) and echoed extraction error text with
garbage code/status, and ``html_sanitize`` accepted str subclasses
(hooks) and echoed an unbounded attacker-chosen type name.
Garbage now fails closed: only exact bounded text, exact TS
file-type verdict shapes consistent with the staged suffix facts,
and judged extraction results cross; secret-named metadata keys
delegate to ``redaction._is_secret_key``.  Encoding/codec/json/
parse/caption/subtitle/chunking judged surfaces and the TS
judgement core itself are not redone.
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Tuple

from .redaction import _is_secret_key

__all__ = [
    "error_parts_or_none",
    "exact_text_or_none",
    "extracted_parts_or_none",
    "filetype_verdict_or_none",
    "filename_or_none",
    "metadata_or_empty",
    "supported_verdict_or_none",
]

_SUFFIX_RE = re.compile(r"^\.[a-z0-9]{1,16}$")
_TYPE_RE = re.compile(r"^[a-z0-9]{1,16}$")
_MIME_RE = re.compile(r"^[a-z0-9][a-z0-9.+-]{0,63}/[a-z0-9][a-z0-9.+-]{0,63}$")
_CODE_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_ACTIONS = frozenset({"delegated", "image", "unsupported"})
_MAX_SUPPORTED = 64
_MAX_TEXT_CHARS = 20_000_000


def exact_text_or_none(value: Any, max_len: int) -> Optional[str]:
    """Exact bounded str copy; subclass hooks never run."""
    if type(value) is not str or type(max_len) is not int:
        return None
    if str.__len__(value) > max_len:
        return None
    return str.__getitem__(value, slice(None))


def filename_or_none(value: Any) -> Optional[str]:
    """Exact bounded filename, no control characters."""
    text = exact_text_or_none(value, 4096)
    if text is None or not text:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    return text


def _supported_lists(verdict: Dict[str, Any]) -> Optional[Tuple[List[str], List[str]]]:
    supported = dict.get(verdict, "supported")
    types = dict.get(verdict, "supported_types")
    if type(supported) is not list or type(types) is not list:
        return None
    if not (1 <= list.__len__(supported) <= _MAX_SUPPORTED):
        return None
    if list.__len__(supported) != list.__len__(types):
        return None
    clean_supported: List[str] = []
    for item in supported:
        text = exact_text_or_none(item, 17)
        if text is None or not _SUFFIX_RE.match(text):
            return None
        clean_supported.append(text)
    clean_types: List[str] = []
    for item in types:
        text = exact_text_or_none(item, 16)
        if text is None or not _TYPE_RE.match(text):
            return None
        clean_types.append(text)
    if len(set(clean_supported)) != len(clean_supported):
        return None
    if sorted(s[1:] for s in clean_supported) != sorted(clean_types):
        return None
    return clean_supported, clean_types


def filetype_verdict_or_none(
    verdict: Any, suffix: str
) -> Optional[Dict[str, Any]]:
    """Exact classify verdict consistent with the staged suffix."""
    if type(verdict) is not dict:
        return None
    if set(dict.keys(verdict)) != {
            "action", "mime", "supported", "supported_types"}:
        return None
    action = exact_text_or_none(dict.get(verdict, "action"), 16)
    mime = exact_text_or_none(dict.get(verdict, "mime"), 128)
    if action not in _ACTIONS or mime is None or not _MIME_RE.match(mime):
        return None
    lists = _supported_lists(verdict)
    if lists is None:
        return None
    supported, types = lists
    known = suffix in supported
    if known and action == "unsupported":
        return None
    if not known and action != "unsupported":
        return None
    if action == "unsupported" and mime != "application/octet-stream":
        return None
    if action != "unsupported" and mime == "application/octet-stream":
        return None
    return {"action": action, "mime": mime,
            "supported": supported, "supported_types": types}


def supported_verdict_or_none(verdict: Any) -> Optional[List[str]]:
    """Exact supported verdict; returns the judged type list."""
    if type(verdict) is not dict:
        return None
    if set(dict.keys(verdict)) != {"supported", "supported_types"}:
        return None
    lists = _supported_lists(verdict)
    if lists is None:
        return None
    return lists[1]


def metadata_or_empty(value: Any) -> Dict[str, Any]:
    """Bounded exact metadata; secret-named keys dropped."""
    if type(value) is not dict:
        return {}
    out: Dict[str, Any] = {}
    for key in list(dict.keys(value))[:64]:
        name = exact_text_or_none(key, 128)
        if name is None or _is_secret_key(name):
            continue
        item = dict.get(value, key)
        if type(item) is str:
            text = exact_text_or_none(item, 4096)
            if text is not None:
                out[name] = text
        elif type(item) is bool or item is None:
            out[name] = item
        elif type(item) is int and abs(item) <= 10 ** 15:
            out[name] = item
        elif type(item) is float and math.isfinite(item):
            out[name] = item
    return out


def extracted_parts_or_none(
    result: Any,
) -> Optional[Tuple[str, str, Optional[str], int, Dict[str, Any]]]:
    """Judged delegated extraction result parts, or None."""
    try:
        text = exact_text_or_none(
            object.__getattribute__(result, "text"), _MAX_TEXT_CHARS)
        file_type = exact_text_or_none(
            object.__getattribute__(result, "file_type"), 16)
        title_raw = object.__getattribute__(result, "title")
        page_count = object.__getattribute__(result, "page_count")
        metadata = object.__getattribute__(result, "metadata")
    except Exception:  # noqa: BLE001 - garbage result, fail closed
        return None
    if text is None or file_type is None or not _TYPE_RE.match(file_type):
        return None
    if title_raw is None:
        title = None
    else:
        title = exact_text_or_none(title_raw, 4096)
        if title is None:
            return None
    if type(page_count) is not int or not (0 <= page_count <= 100000):
        return None
    return text, file_type, title, page_count, metadata_or_empty(metadata)


def error_parts_or_none(exc: Any) -> Tuple[str, int]:
    """Judged extraction error code/status; text never echoed."""
    try:
        code = exact_text_or_none(
            object.__getattribute__(exc, "code"), 64)
        status = object.__getattribute__(exc, "http_status")
    except Exception:  # noqa: BLE001
        return "extraction_failed", 422
    if code is None or not _CODE_RE.match(code):
        code = "extraction_failed"
    if type(status) is not int or not (400 <= status <= 599):
        status = 422
    return code, status
