"""Patch shape judgement sole authority (patch-check 20261226).

The patcher is what a human reviews before self-modification lands,
so its shapes must never lie: before this, a newline-only or CRLF
change and an empty-file creation produced an EMPTY diff (the
reviewer saw no change), garbage edit lists/caps crashed instead of
refusing, ``render`` container fields repr-rode or crashed,
``apply_edits`` accepted duplicate paths and half-applied a batch
before hitting an illegal edit, and ``read_text`` on a FIFO hung
forever.  Write faces refuse with InvalidEdit at the call site;
this module only judges shapes, delegating to selfmod_value /
capability_value.

patch-check-b adds the generator faces: a finding id of ``..``/``.``
passed the old safe-id regex and wrote records OUTSIDE the output
root, a pre-existing symlink directory did the same, garbage
finding/workspace/out_dir crashed instead of refusing, non-JSON raw
evidence crashed after the record directory was created, duplicate
finding ids silently overwrote each other, and ``_load_findings``
silently dropped non-dict gaps.  ``apply_edits`` also half-applied
when a write failed mid-batch and silently replaced symlink/FIFO
targets.
"""
from __future__ import annotations
from src.common.policy_value import CONCRETE_PATH_TYPE_NAMES

import math
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from .capability_value import single_line_or_none, text_or_none
from .ledger_value import MAX_SELFMOD_EDITS
from .selfmod_value import bounded_positive_int, command_tokens_or_none, edit_shape_ok

MAX_PATCH_BYTES = 64 * 1024 * 1024
MAX_FINDINGS = 10_000
MAX_REPORT_BYTES = 16 * 1024 * 1024

_SAFE_ID = re.compile(r"^[A-Za-z0-9._-]{1,120}$")


def judged_edits(value: Any) -> Optional[List[Any]]:
    """Edit list only: list/tuple, bounded, each path/content shaped."""
    if type(value) not in (list, tuple) or len(value) > MAX_SELFMOD_EDITS:
        return None
    rows = list(value)
    for edit in rows:
        if not edit_shape_ok(getattr(edit, "path", None),
                             getattr(edit, "content", None)):
            return None
    return rows


def judged_cap(value: Any) -> Optional[int]:
    """Byte cap: real int in bounds; bool/str/float never coerce."""
    return bounded_positive_int(value, MAX_PATCH_BYTES)


def judged_label(value: Any, fallback: str) -> str:
    return single_line_or_none(value) or fallback


def judged_diff_text(value: Any) -> str:
    text = text_or_none(value, MAX_PATCH_BYTES)
    return text if text else "（无差异）"


def judged_command(value: Any) -> str:
    tokens = command_tokens_or_none(value)
    return " ".join(tokens) if tokens else "未配置"


def safe_finding_id_or_none(value: Any) -> Optional[str]:
    """Finding id that is ONE plain directory name, never ``.``/``..``.

    Dot-only and leading/trailing-dot ids escape or alias the output
    root (``root / ".."`` is its parent); they are refused, not
    sanitised into a different finding's directory.
    """
    if not isinstance(value, str) or not _SAFE_ID.match(value):
        return None
    if value.startswith(".") or value.endswith("."):
        return None
    return value


def path_or_none(value: Any) -> Optional[Path]:
    """Real path shape only: str/PathLike text, no NUL/surrogate/control."""
    if type(value) is str or (type(value).__module__ == "pathlib" and type(value).__name__ in CONCRETE_PATH_TYPE_NAMES):
        try:
            text = os.fspath(value)
        except (TypeError, ValueError):
            return None
    else:
        return None
    if type(text) is not str or not text.strip():
        return None
    if any(ord(ch) < 32 or 0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return None
    return Path(text)


def sequence_or_none(value: Any, high: int = MAX_FINDINGS) -> Optional[List[Any]]:
    """Bounded list/tuple only; a bare string is never iterated per char."""
    if type(value) not in (list, tuple) or len(value) > high:
        return None
    return list(value)


def clean_surrogates(value: Any) -> str:
    """Text with lone surrogates removed (they cannot be written UTF-8)."""
    if not isinstance(value, str):
        return ""
    return "".join(ch for ch in value if not 0xD800 <= ord(ch) <= 0xDFFF)


def json_safe(value: Any, _depth: int = 0) -> Any:
    """Bounded JSON-writable copy of untrusted evidence.

    Non-serializable values, NaN/inf and over-deep/over-wide containers
    read as ``None``/truncated instead of crashing the record write
    after its directory already exists; surrogate text is cleaned.
    """
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, str):
        return clean_surrogates(value)
    if _depth >= 8:
        return None
    if isinstance(value, dict):
        out: Dict[str, Any] = {}
        for key, item in list(dict.items(value))[:200]:
            if isinstance(key, str):
                out[clean_surrogates(key)] = json_safe(item, _depth + 1)
        return out
    if type(value) in (list, tuple):
        return [json_safe(item, _depth + 1) for item in list(value)[:1000]]
    return None
