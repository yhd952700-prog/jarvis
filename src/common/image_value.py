"""Image generation shape judgement sole authority (image-check).

Residual surface after vision/multimodal/image-ref checks:
``media_out_dir(kind)`` accepted ``../../``/absolute/container
kinds and mkdir'd outside the data dir, bool/float sides and
seeds were int()-truncated, container/surrogate prompts crashed
with AttributeError/UnicodeEncodeError, container out_dir /
out_path crashed, and ``MediaImage`` direct construction stored
garbage.  Engine dispatch/clamp/fallback judgement stays with
the TS cores; this module only judges shapes.
"""
from __future__ import annotations

import math
import re
import unicodedata
from pathlib import Path
from typing import Any, Optional

MAX_PROMPT_CHARS = 10_000
MAX_RESPONSE_BYTES = 20 * 1024 * 1024
MAX_PIXELS = 16 * 1024 * 1024
_KIND_RE = re.compile(r"[a-z][a-z0-9_-]{0,31}\Z")
_TOKEN_RE = re.compile(r"[a-z][a-z0-9_-]{0,63}\Z")
_INT_RE = re.compile(r"[+-]?\d{1,18}\Z")


def image_kind(value: Any) -> Optional[str]:
    """Single-segment media kind token, else None.

    Exact str only (evil subclass hooks never run); a fullwidth
    spelling is the same kind, not garbage (image-check-b).
    """
    if type(value) is not str or len(value) > 128:
        return None
    text = unicodedata.normalize("NFKC", value).strip().lower()
    return text if _KIND_RE.fullmatch(text) else None


def image_token(value: Any) -> Optional[str]:
    """Engine/format token: strip/lower closed shape, else None.

    Exact str only; fullwidth spelling reads the true token.
    """
    if type(value) is not str or len(value) > 256:
        return None
    text = unicodedata.normalize("NFKC", value).strip().lower()
    return text if _TOKEN_RE.fullmatch(text) else None


def image_prompt(value: Any) -> Optional[str]:
    """Prompt text: stripped str, bounded, UTF-8 encodable.

    Empty string stays empty (the TS gate owns the empty-prompt
    verdict); garbage/oversize/surrogates read None.
    """
    if type(value) is not str:
        return None
    if any(unicodedata.category(ch) == "Cs" for ch in value):
        return None  # surrogates refuse, never strip to valid
    # Bidi/invisible format controls stripped (vision text rule):
    # perceived prompt cannot forge display order; newline/tab
    # and ZWNJ/ZWJ keep.
    text = "".join(
        ch for ch in value
        if ch in ("\n", "\t", "\u200c", "\u200d")
        or unicodedata.category(ch) not in ("Cc", "Cf", "Cs", "Zl", "Zp")
    ).strip()
    if len(text) > MAX_PROMPT_CHARS:
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text


def image_int(value: Any) -> Optional[int]:
    """True integer or integer string; bool/float never truncate."""
    if type(value) is bool:
        return None
    if type(value) is int:
        return value if abs(value) <= 10**18 else None
    if type(value) is float:
        if math.isfinite(value) and value.is_integer() and abs(value) <= 10**18:
            return int(value)
        return None
    if type(value) is str and len(value) <= 64 \
            and _INT_RE.fullmatch(value.strip()):
        return int(value.strip())
    return None


def image_path(value: Any) -> Optional[Path]:
    """Path/str path without NUL/surrogates, else None."""
    if type(value).__name__ in ("PosixPath", "WindowsPath") \
            and type(value).__module__ == "pathlib":
        text = str(value)
    elif type(value) is str:
        text = value
    else:
        return None
    if not text or len(text) > 4096 or "\x00" in text:
        return None
    # Windows alias segments refuse (path_value authority):
    # CON/ADS/fullwidth-separator/trailing-space names would
    # open a different file on Windows than judged here.
    from src.common.path_value import alias_component_or_none
    normalized = unicodedata.normalize("NFKC", text)
    if normalized != text and any(
            ch in text for ch in "／＼："):
        return None
    for segment in re.split(r"[/\\]", text):
        if segment in ("", ".", ".."):
            continue
        if ":" in segment and len(segment) == 2 \
                and segment[0].isalpha():
            continue  # drive letter
        if alias_component_or_none(segment) is None:
            return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return Path(text)


def image_out_dir(value: Any) -> Optional[Path]:
    """Output directory path; an existing file is not a directory."""
    path = image_path(value)
    if path is None:
        return None
    try:
        if path.exists() and not path.is_dir():
            return None
    except OSError:
        return None
    return path


# image-check 2026-12-27: dual-engine image adapter envelope
# judgement delegates failure_value, no second copy.
def judged_image_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_image_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_image_params(value):
    """Real mapping params, secret-named keys dropped; else None.

    Typed facts whose names merely contain a secret word
    (engine_token/needs_key/keyword) survive when scalar.
    """
    from src.common.failure_value import failure_params_or_none
    cleaned = failure_params_or_none(value)
    if cleaned is None or not isinstance(value, dict):
        return cleaned
    for key in ("engine_token", "needs_key", "keyword"):
        fact = value.get(key)
        if isinstance(fact, (str, bool)) and len(str(fact)) <= 128:
            cleaned[key] = fact
    return cleaned


def image_error_parts(error, label):
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts
