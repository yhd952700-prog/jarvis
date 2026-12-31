"""Digest shape judgement sole authority (digest-check 20261227,
residual shapes digest-check-c 20261228).

A digest (daily/evening/missed summary, share-package digest) is
built from stored rows that may be tampered: one garbage row must
never crash the whole summary, a disabled-as-string routine must
never notify, container/secret/invisible text must never ride
into the summary, shadow vocabulary must read the true word,
duplicate rows count once, and garbage package rows must never
produce a digest that could match. Hash shape delegates to
hash_value, secret shape to distill_value, shadow folding to
principal_names, share relpaths to market_value/archive_value.
Exact types only; subclass hooks never run.
"""
from __future__ import annotations

import math
import re
import unicodedata
from typing import Any, Optional

from .hash_value import judged_sha256
from .policy_value import JOINER_CHARS

__all__ = ["digest_epoch_or_none", "digest_text", "digest_rows",
           "digest_word", "digest_owner_ok", "package_digest_rows"]

_MAX_EPOCH = 4102444800.0  # 2100-01-01
_MAX_TEXT = 300
_MAX_SCAN_TEXT = 20000
_MAX_ROWS = 1000
_MAX_SCAN_ROWS = 100000
_MAX_FILES = 10000
_MAX_TOTAL = 512 * 1024 * 1024
_BIDI = frozenset(
    chr(c) for c in (*range(0x202A, 0x202F), *range(0x2066, 0x206A),
                     0xFEFF, 0x200E, 0x200F))
_ENCODED = re.compile(r"%[0-9a-fA-F]{2}|&#[0-9]+;|&#x[0-9a-fA-F]+;")


def digest_epoch_or_none(value: Any) -> Optional[float]:
    """Finite in-range epoch number (exact int/float only)."""
    if type(value) is int:
        if value < 0 or value > _MAX_EPOCH:
            return None
        return float(value)
    if type(value) is not float:
        return None
    if not math.isfinite(value) or value < 0 or value > _MAX_EPOCH:
        return None
    return value + 0.0  # -0.0 reads canonical 0.0


def _unsafe_text(text: str) -> bool:
    for ch in text:
        if ch in _BIDI:
            return True
        if unicodedata.category(ch) in ("Cc", "Cf", "Co", "Cn",
                                        "Zl", "Zp") \
                and ch not in "\t\n":
            # ZWJ/ZWNJ (Cf) keep for emoji sequences.
            if ch not in JOINER_CHARS:
                return True
    from .distill_value import secret_shaped
    return secret_shaped(text)


def digest_text(value: Any, fallback: str = "") -> str:
    """Bounded exact text only; secret/invisible/container text
    reads the (likewise judged) fallback."""
    if type(value) is str:
        text = value[:_MAX_SCAN_TEXT].strip()
        if text and not _unsafe_text(text):
            return text[:_MAX_TEXT]
    if type(fallback) is str and fallback:
        text = fallback[:_MAX_SCAN_TEXT].strip()
        if text and not _unsafe_text(text):
            return text[:_MAX_TEXT]
    return ""


def digest_rows(value: Any) -> list:
    """Exact dict rows of an exact list, bounded scan collecting
    judged rows to the cap (garbage prefix never hides real rows,
    unbounded stock never rides whole)."""
    if type(value) is not list:
        return []
    rows = []
    for row in value[:_MAX_SCAN_ROWS]:
        if type(row) is dict:
            rows.append(row)
            if len(rows) >= _MAX_ROWS:
                break
    return rows


def digest_word(value: Any, vocab) -> Optional[str]:
    """Vocabulary word by exact or shadow spelling, else None."""
    if type(value) is not str or len(value) > 128 or type(vocab) not in (
            tuple, list, set, frozenset, dict):
        return None
    from .principal_names import shadow_fold_text
    folded = shadow_fold_text(value).strip()
    for word in vocab:
        if type(word) is str and shadow_fold_text(word) == folded:
            return word
    return None


def digest_owner_ok(row: Any, owner: Any) -> bool:
    """A row naming another owner never rides this owner's digest;
    rows without an owner field keep the store's own filtering."""
    if type(row) is not dict:
        return False
    named = dict.get(row, "owner_account_id")
    if named is None:
        return True
    if type(named) is not str or type(owner) is not str:
        return False
    from .principal_names import shadow_fold_text
    return shadow_fold_text(named).strip() == \
        shadow_fold_text(owner).strip()


def package_digest_rows(value: Any) -> Optional[list]:
    """Judged (path, sha256, size) rows or None on any garbage.

    Producer shape is exactly path/sha256/size, at most 10000
    files totalling 512MiB; paths are judged share relpaths
    (traversal/ADS/device/encoded forms refuse), shadow/case
    duplicate paths refuse."""
    if type(value) not in (list, tuple) or not value \
            or len(value) > _MAX_FILES:
        return None
    from .archive_value import archive_relpath_or_none
    from .market_value import share_relpath
    from .principal_names import shadow_fold_text
    rows = []
    seen = set()
    total = 0
    for item in value:
        if type(item) is not dict or set(dict.keys(item)) != {
                "path", "sha256", "size"}:
            return None
        path = dict.get(item, "path")
        sha = judged_sha256(dict.get(item, "sha256"))
        size = dict.get(item, "size")
        if type(path) is not str or _ENCODED.search(path) \
                or share_relpath(path) != path \
                or archive_relpath_or_none(path) != path \
                or sha is None or type(size) is not int \
                or size < 0 or size > _MAX_TOTAL:
            return None
        folded = shadow_fold_text(path).casefold()
        if folded in seen:
            return None
        seen.add(folded)
        total += size
        if total > _MAX_TOTAL:
            return None
        rows.append((path, sha, size))
    return sorted(rows)
