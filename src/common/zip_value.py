"""Archive write/read/extract shape judgement sole authority (zip-check).

Residual faces proved in temp dirs: ``backup_zip_create`` followed a
pre-planted symlink at its predictable target and overwrote the
victim, same-second backups overwrote each other, garbage labels
(``..``/newline/reserved) and evil ``str`` hooks crossed;
``verify_bundle`` read members unbounded (zip-bomb into memory) and
echoed member names/exceptions; wake-model extraction had no member
count, declared-size or duplicate judgement and echoed member names.
Member-path judgement delegates ``archive_value``; nothing echoes.

archive-check-b: garbage/huge caps crashed or widened the exact
text and declared-size judgement, and backup labels carried
invisible/secret-shaped/NFD names into filenames.
"""
from __future__ import annotations

import os
import re
import unicodedata
from pathlib import Path
from typing import Any, BinaryIO, Optional

from src.common.archive_value import archive_relpath_or_none
from src.common.path_value import component_or_none

__all__ = [
    "MAX_EXTRACT_MEMBERS",
    "MAX_EXTRACT_FILE_BYTES",
    "MAX_EXTRACT_TOTAL_BYTES",
    "MAX_VERIFY_MEMBERS",
    "MAX_VERIFY_MEMBER_BYTES",
    "MAX_VERIFY_TOTAL_BYTES",
    "backup_label_or_none",
    "declared_size_or_none",
    "exact_text_or_none",
    "member_key_or_none",
    "open_fresh_file",
]

MAX_EXTRACT_MEMBERS = 1024
MAX_EXTRACT_FILE_BYTES = 256 * 1024 * 1024
MAX_EXTRACT_TOTAL_BYTES = 512 * 1024 * 1024
MAX_VERIFY_MEMBERS = 512
MAX_VERIFY_MEMBER_BYTES = 16 * 1024 * 1024
MAX_VERIFY_TOTAL_BYTES = 64 * 1024 * 1024

_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_LABEL_BAD = re.compile(r'[/\\:*?"<>|]')
_RESERVED = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)


def exact_text_or_none(value: Any, max_chars: int) -> Optional[str]:
    """Exact bounded ``str`` only; subclass hooks never run."""
    if type(max_chars) is not int or not 0 <= max_chars <= 1_000_000:
        return None
    if type(value) is not str or len(value) > max_chars:
        return None
    return value


def backup_label_or_none(value: Any) -> Optional[str]:
    """Safe single-segment backup label; garbage None."""
    text = exact_text_or_none(value, 60)
    if text is None:
        return None
    label = unicodedata.normalize("NFC", text.strip())
    if (not label or label.startswith(".") or label.endswith((".", " "))
            or _CONTROL.search(label) or _LABEL_BAD.search(label)
            or label.split(".")[0].rstrip(". ").upper() in _RESERVED
            or any(ch != " " and unicodedata.category(ch) == "Zs"
                   for ch in label)
            or component_or_none(label) is None):
        return None
    return label


def declared_size_or_none(value: Any, cap: int) -> Optional[int]:
    """Exact non-negative declared size within ``cap``; garbage None."""
    if type(cap) is not int or not 0 <= cap <= 2 ** 63 - 1:
        return None
    if type(value) is not int or value < 0 or value > cap:
        return None
    return value


def member_key_or_none(value: Any) -> Optional[str]:
    """Normalised duplicate key for an archive member; garbage None."""
    rel = archive_relpath_or_none(value)
    if rel is None:
        return None
    return rel.casefold()


def open_fresh_file(path: Path) -> BinaryIO:
    """Create ``path`` exclusively, never following a symlink.

    Raises ``FileExistsError`` when anything (file, symlink, dir)
    already sits there, so callers number onward instead of
    overwriting an existing backup or a planted link target.
    """
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags, 0o600)
    return os.fdopen(fd, "wb")
