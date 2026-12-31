"""Hash shape judgement sole authority (hash-check 20261227).

An expected hash is a gate, not a hint: empty/missing/container
expected values must never skip verification (weights verify read
empty sha as available, skill runtime/sandbox ran scripts with no
recorded hash, encrypted backup opened with payload hash stripped),
garbage must never crash the gate (weights download container
expected raised TypeError), and a valid uppercase digest is the
same digest, not a mismatch. Chain/hub/index digest judgement
predates this module for their own surfaces; new hash gates judge
here, never re-implemented.
"""
from __future__ import annotations

import re
from typing import Any, Optional

__all__ = ["judged_sha256", "sha256_matches"]

_SHA256_RE = re.compile(r"[0-9a-fA-F]{64}")


def judged_sha256(value: Any) -> Optional[str]:
    """Real 64-hex digest text, normalised lowercase; else None."""
    # Exact str, one strip: an evil subclass answering strip()
    # twice (valid, then another digest/secret) rode the gate
    # as the judged digest (checksum-check-c). ASCII padding
    # only; shadow whitespace is not the digest spelling.
    if type(value) is str and len(value) <= 512:
        text = value.strip(" \t\r\n")
        if _SHA256_RE.fullmatch(text):
            return text.lower()
    return None


def sha256_matches(actual: Any, expected: Any) -> bool:
    """True only when both sides are real digests and equal."""
    judged_actual = judged_sha256(actual)
    judged_expected = judged_sha256(expected)
    return judged_actual is not None and judged_actual == judged_expected
