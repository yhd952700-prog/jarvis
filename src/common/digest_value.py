"""Digest shape judgement sole authority (digest-check 20261227).

A digest (daily/evening/missed summary, share-package digest) is
built from stored rows that may be tampered: one garbage row must
never crash the whole summary, a disabled-as-string routine must
never notify, container text must never ride into the summary,
and garbage package rows must never produce a digest that could
match. Hash shape delegates to hash_value.
"""
from __future__ import annotations

import math
from typing import Any, Optional

from .hash_value import judged_sha256

__all__ = ["digest_epoch_or_none", "digest_text", "digest_rows",
           "package_digest_rows"]

_MAX_EPOCH = 4102444800.0  # 2100-01-01
_MAX_TEXT = 300


def digest_epoch_or_none(value: Any) -> Optional[float]:
    """Finite in-range epoch number (bool/str/container rejected)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    epoch = float(value)
    if not math.isfinite(epoch) or epoch < 0 or epoch > _MAX_EPOCH:
        return None
    return epoch


def digest_text(value: Any, fallback: str = "") -> str:
    """Bounded real text only; containers/numbers read fallback."""
    if isinstance(value, str) and value.strip():
        return value.strip()[:_MAX_TEXT]
    return fallback


def digest_rows(value: Any) -> list:
    """Only dict rows of a real list; anything else reads empty."""
    if not isinstance(value, list):
        return []
    return [row for row in value if isinstance(row, dict)]


def package_digest_rows(value: Any) -> Optional[list]:
    """Judged (path, sha256, size) rows or None on any garbage."""
    if not isinstance(value, (list, tuple)) or not value:
        return None
    rows = []
    seen = set()
    for item in value:
        if not isinstance(item, dict):
            return None
        path = item.get("path")
        sha = judged_sha256(item.get("sha256"))
        size = item.get("size")
        if (not isinstance(path, str) or not path.strip()
                or "\x00" in path or "\n" in path or sha is None
                or isinstance(size, bool)
                or not isinstance(size, int) or size < 0
                or path in seen):
            return None
        seen.add(path)
        rows.append((path, sha, size))
    return sorted(rows)
