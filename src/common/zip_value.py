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

zip-check-b: fullwidth labels were a second backup identity,
homoglyph/filler/noncharacter/pure-punctuation labels rode into
filenames, exact text carried filler/noncharacters, and an
evil ``Path`` subclass hook ran (echoing) in ``open_fresh_file``.
Shadow judgement delegates ``archive_value`` helpers.

zip-check-d: variant/wrapped labels rode beside the member face
that already refused them, a file ancestor planned beside its
descendant crashed extraction mid-write leaving a partial tree,
and encrypted/unknown-method members were only discovered while
reading.  Label judgement delegates ``archive_relpath_or_none``;
the member plan and readable-header judgement live here.
"""
from __future__ import annotations

from src.common.policy_value import WINDOWS_RESERVED_STEMS, CONCRETE_PATH_TYPE_NAMES
from src.common.policy_value import UNASSIGNED_PRIVATE_CATEGORIES
from src.common.policy_value import TRAILING_DOT_OR_SPACE

import os
import re
import unicodedata
from pathlib import Path
from typing import Any, BinaryIO, Optional

from src.common.archive_value import (
    _encoded_or_split_secret,
    _filler_or_noncharacter,
    _has_substance,
    _joiner_edge,
    _mixed_homoglyph,
    archive_relpath_or_none,
)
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
    "member_plan_or_none",
    "open_fresh_file",
    "zip_member_readable",
]

MAX_EXTRACT_MEMBERS = 1024
MAX_EXTRACT_FILE_BYTES = 256 * 1024 * 1024
MAX_EXTRACT_TOTAL_BYTES = 512 * 1024 * 1024
MAX_VERIFY_MEMBERS = 512
MAX_VERIFY_MEMBER_BYTES = 16 * 1024 * 1024
MAX_VERIFY_TOTAL_BYTES = 64 * 1024 * 1024

_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_LABEL_BAD = re.compile(r'[/\\:*?"<>|]')
_RESERVED = WINDOWS_RESERVED_STEMS


def exact_text_or_none(value: Any, max_chars: int) -> Optional[str]:
    """Exact bounded ``str`` only; subclass hooks never run."""
    if type(max_chars) is not int or not 0 <= max_chars <= 1_000_000:
        return None
    if type(value) is not str or len(value) > max_chars \
            or _filler_or_noncharacter(value):
        return None
    return value


def backup_label_or_none(value: Any) -> Optional[str]:
    """Safe single-segment backup label; garbage None."""
    text = exact_text_or_none(value, 60)
    if text is None:
        return None
    if any(ch != " " and unicodedata.category(ch) == "Zs"
           for ch in text):
        return None
    label = re.sub(
        " {2,}", " ",
        unicodedata.normalize("NFKC", text.strip()))
    if (not label or label.startswith(".") or label.endswith(TRAILING_DOT_OR_SPACE)
            or _encoded_or_split_secret(label)
            or unicodedata.category(label[0]).startswith("M")
            or any(unicodedata.category(ch) in UNASSIGNED_PRIVATE_CATEGORIES
                   for ch in label)
            or _filler_or_noncharacter(label)
            or _mixed_homoglyph(label) or _joiner_edge(label)
            or not _has_substance(label)
            or _CONTROL.search(label) or _LABEL_BAD.search(label)
            or label.split(".")[0].rstrip(". ").upper() in _RESERVED
            or any(ch != " " and unicodedata.category(ch) == "Zs"
                   for ch in label)
            or archive_relpath_or_none(label) is None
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


def member_plan_or_none(pairs: Any) -> Optional[list]:
    """Judged member keys for a whole archive; collision None.

    ``pairs`` is ``(name, is_dir)`` per member.  Duplicate keys
    refuse, and so does a file ancestor planned beside its
    descendant (``a`` + ``a/b.txt``): extraction used to crash
    mid-write on that shape and leave a partial tree.  An
    explicit directory ancestor (``a/`` + ``a/b.txt``) is the
    legitimate spelling and keeps.
    """
    if type(pairs) not in (list, tuple):
        return None
    keys = []
    file_keys = []
    for pair in pairs:
        if type(pair) not in (list, tuple) or len(pair) != 2 \
                or type(pair[1]) is not bool:
            return None
        key = member_key_or_none(pair[0])
        if key is None or key in keys:
            return None
        keys.append(key)
        if not pair[1]:
            file_keys.append(key)
    for key in file_keys:
        if any(other != key and other.startswith(key + "/")
               for other in keys):
            return None
    return keys


def zip_member_readable(flag_bits: Any, compress_type: Any) -> bool:
    """Header judgement: unencrypted, supported compression.

    Encrypted and unknown-method members used to surface only
    while reading (``RuntimeError`` / ``NotImplementedError``
    mid-extraction or mid-verify); judge the header first.
    """
    if type(flag_bits) is not int or type(compress_type) is not int:
        return False
    if flag_bits & 0x1:
        return False
    supported = {0, 8}  # stored, deflated
    try:
        __import__("bz2")
        supported.add(12)
    except ImportError:
        pass
    try:
        __import__("lzma")
        supported.add(14)
    except ImportError:
        pass
    return compress_type in supported


def open_fresh_file(path: Path) -> BinaryIO:
    """Create ``path`` exclusively, never following a symlink.

    Raises ``FileExistsError`` when anything (file, symlink, dir)
    already sits there, so callers number onward instead of
    overwriting an existing backup or a planted link target.
    """
    if type(path) not in (Path,) and not (
            type(path).__name__ in CONCRETE_PATH_TYPE_NAMES
            and type(path).__module__ == "pathlib"):
        raise ValueError("invalid backup path")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags, 0o600)
    return os.fdopen(fd, "wb")
