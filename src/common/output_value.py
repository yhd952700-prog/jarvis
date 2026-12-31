"""Task-output judgement (output check 2026-12-27).

Single authority for reading a task/tool result back as user text,
artifact paths and citable sources.  Before this, ``llm_support``
dumped the raw dict as JSON (secret keys included), read bool /
negative ``bytes`` as a disk-verified size, let control characters
and 100k-char paths ride into the summary, counted a garbage
``success`` shape (``"false"``, ``0``) as produced, crashed on
evil dict subclasses / deep nesting with the secret in the
exception, and returned live source dicts with secret fields.

Rules: only plain dict/list/tuple shapes are read (subclass hooks
never run); secret-named keys never ride; text is bounded and
control-cleaned; a present ``success`` must be exactly True/False
or the receipt is garbage and not produced; paths are bounded
single-line without ``..`` segments; sources are cleaned copies
with http(s) URLs only.
"""
from __future__ import annotations

import json
import math
import unicodedata
from typing import Any
from src.common.policy_value import (
    JOINER_CHARS, int_in_range_or_none, HTTP_SCHEME_PREFIXES)
from src.common.policy_value import CONTROL_FORMAT_CATEGORIES

_MAX_TEXT = 20000
_MAX_DUMP = 2000
_MAX_PATH = 1024
_MAX_PATHS = 100
_MAX_SOURCES = 100
_MAX_DEPTH = 8
_MAX_ITEMS = 100
_SECRET_PARTS = ("api_key", "apikey", "access_token", "refresh_token",
                 "secret", "password", "passwd", "credential",
                 "private_key", "auth_token", "session_key")
_SECRET_EXACT = frozenset({"key", "token", "auth", "cookie"})
_KEEP = frozenset({"token_count", "tokens_used", "key_points"})


def _secret_key(key: Any) -> bool:
    if not isinstance(key, str):
        return True
    low = key.strip().lower()
    if low in _KEEP:
        return False
    return low in _SECRET_EXACT or any(p in low for p in _SECRET_PARTS)


def _clean(value: Any, cap: int, *, multiline: bool = False) -> str:
    if not isinstance(value, str):
        return ""
    out = []
    for char in value[:cap * 2]:
        code = ord(char)
        if 0xD800 <= code <= 0xDFFF:
            continue
        if multiline is True and char in "\n\t":
            out.append(char)
            continue
        if unicodedata.category(char) in CONTROL_FORMAT_CATEGORIES \
                and char not in JOINER_CHARS:
            out.append(" ")
        else:
            out.append(char)
    text = "".join(out)
    if multiline is not True:
        text = " ".join(text.split())
    return text.strip()[:cap].strip()


def judged_path(value: Any) -> str:
    """Bounded single-line artifact path, "" if garbage/traversal."""
    if not isinstance(value, str):
        return ""
    raw = value.strip()
    if not raw or len(raw) > _MAX_PATH:
        return ""
    if any(unicodedata.category(c) in CONTROL_FORMAT_CATEGORIES for c in raw):
        return ""
    parts = raw.replace("\\", "/").split("/")
    if ".." in parts:
        return ""
    return raw


def _judged_bytes(value: Any) -> int | None:
    return int_in_range_or_none(value, 0, 2 ** 63 - 1)


def _clean_value(value: Any, depth: int) -> Any:
    if depth > _MAX_DEPTH:
        return None
    if value is None or isinstance(value, bool):
        return value
    if type(value) is int:
        return value if abs(value) <= 2 ** 63 - 1 else None
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, str):
        return _clean(value, 500, multiline=True)
    if type(value) is list or type(value) is tuple:
        return [_clean_value(v, depth + 1)
                for v in list(value)[:_MAX_ITEMS]]
    if type(value) is dict:
        out = {}
        for key, item in list(value.items())[:_MAX_ITEMS]:
            if _secret_key(key):
                continue
            out[_clean(key, 100)] = _clean_value(item, depth + 1)
        return out
    return None


def output_text(value: Any, _depth: int = 0) -> str:
    """Flatten a task output into bounded user-readable text."""
    if value is None or isinstance(value, bool) or _depth > _MAX_DEPTH:
        return ""
    if isinstance(value, str):
        return _clean(value, _MAX_TEXT, multiline=True)
    if type(value) is dict:
        path = ""
        for key in ("rel_path", "path", "saved_path"):
            path = judged_path(value.get(key))
            if path:
                break
        if path:
            size = _judged_bytes(value.get("bytes"))
            if size is not None and value.get("verified") is True:
                suffix = f"（磁盘回读 {size} 字节）"
            elif size is not None:
                suffix = f"（{size} 字节）"
            else:
                suffix = ""
            return f"已写入文件 {path}{suffix}"
        if value.get("success") is False:
            for key in ("error", "message", "reason"):
                text = _clean(value.get(key), _MAX_DUMP, multiline=True)
                if text:
                    return text
        for key in ("result", "text", "summary", "content",
                    "answer", "output"):
            candidate = value.get(key)
            if isinstance(candidate, str):
                text = _clean(candidate, _MAX_TEXT, multiline=True)
                if text:
                    return text
            elif type(candidate) in (dict, list, tuple):
                nested = output_text(candidate, _depth + 1)
                if nested:
                    return nested
        try:
            return json.dumps(_clean_value(value, 0),
                              ensure_ascii=False)[:_MAX_DUMP]
        except (TypeError, ValueError, RecursionError):
            return ""
    if type(value) in (list, tuple):
        parts, total = [], 0
        for item in list(value)[:_MAX_ITEMS]:
            part = output_text(item, _depth + 1)
            if part:
                parts.append(part)
                total += len(part)
                if total >= _MAX_DUMP:
                    break
        return "；".join(parts)[:_MAX_DUMP]
    if type(value) is int:
        return str(value)
    if type(value) is float:
        return str(value) if math.isfinite(value) else ""
    return ""


def artifact_paths(value: Any) -> list:
    """Judged artifact paths a tool output claims (bounded, deduped)."""
    if type(value) is not dict:
        return []
    paths: list = []

    def add(candidate: Any) -> None:
        path = judged_path(candidate)
        if path and path not in paths and len(paths) < _MAX_PATHS:
            paths.append(path)

    if judged_path(value.get("rel_path")):
        add(value.get("rel_path"))
    else:
        for key in ("path", "saved_path", "file_path"):
            add(value.get(key))
    for key in ("artifacts", "files", "outputs"):
        items = value.get(key)
        if type(items) is not list:
            continue
        for item in items[:_MAX_ITEMS]:
            if isinstance(item, str):
                add(item)
            elif type(item) is dict:
                for sub in ("path", "file_path"):
                    add(item.get(sub))
    return paths


def result_sources(value: Any) -> list:
    """Cleaned citable source copies (http/https URL required)."""
    if type(value) is not dict:
        return []
    sources = value.get("sources")
    if type(sources) is not list:
        return []
    out = []
    for item in sources[:_MAX_SOURCES]:
        if type(item) is not dict:
            continue
        url = item.get("url")
        if not isinstance(url, str):
            continue
        url = url.strip()
        if len(url) > 2048 or not url.lower().startswith(
                HTTP_SCHEME_PREFIXES):
            continue
        if any(c.isspace() or unicodedata.category(c) in CONTROL_FORMAT_CATEGORIES
               for c in url):
            continue
        out.append({
            "url": url,
            "title": _clean(item.get("title"), 500),
            "site": _clean(item.get("site"), 200),
            "published_at": _clean(item.get("published_at"), 100),
        })
    return out


def output_failed(value: Any) -> bool:
    """True when the receipt is an explicit or garbage failure shape."""
    if type(value) is dict and "success" in value:
        return value.get("success") is not True
    return False
