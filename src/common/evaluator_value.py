"""Human-evaluator shape judgement sole authority.

Evaluator-check 20261227: HumanEvaluationManager overwrote
annotators on duplicate registration, crashed on container ids,
stored secret item_data verbatim, kept bare-string criteria as a
string, accepted garbage priority, let ghost/unassigned
annotators submit NaN/container ratings repeatedly (inflating
stats), accepted infinite gold ratings (inf deviation), stored
container adjudication verbatim, crashed on garbage auto-assign
counts, and crashed stats/quality/consensus on tampered rows.
This module judges those shapes fail-closed; stock bad rows are
skipped on read, never rewritten or deleted here. Secret-key
detection delegates to payload_value.secret_key (no copy).
"""
from __future__ import annotations

import math
from typing import Any, Optional

from src.common.payload_value import secret_key

__all__ = [
    "annotation_row_or_none", "clean_item_data", "judged_criteria",
    "judged_id", "judged_ratings", "judged_text", "lookup_id",
    "nonneg_number", "positive_count",
]

MAX_ID = 256
MAX_TEXT = 10000
MAX_CRITERIA = 64
MAX_RATING = 1e6
MAX_ITEMS = 512
MAX_DEPTH = 6


def _bad_text(value: Any, limit: int) -> bool:
    return (type(value) is not str or len(value) > limit or any(
        ord(c) < 32 and c not in "\n\t" or 0x7F <= ord(c) <= 0x9F
        or 0xD800 <= ord(c) <= 0xDFFF for c in value))


def judged_id(value: Any) -> Optional[str]:
    """Exact bounded single-line non-blank id, else None."""
    if _bad_text(value, MAX_ID) or not value.strip() \
            or "\n" in value or "\t" in value:
        return None
    return value


def lookup_id(value: Any) -> Optional[str]:
    return judged_id(value)


def judged_text(value: Any, limit: int = MAX_TEXT) -> Optional[str]:
    if _bad_text(value, limit):
        return None
    return value


def judged_criteria(value: Any) -> Optional[list]:
    """Criteria list: bare string is one criterion; judged,
    deduped, bounded, non-empty, else None."""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) or not 1 <= len(value) <= MAX_CRITERIA:
        return None
    out = []
    for item in value:
        name = judged_id(item)
        if name is None:
            return None
        if name not in out:
            out.append(name)
    return out or None


def judged_ratings(value: Any) -> Optional[dict]:
    """Ratings: exact dict, judged keys, finite exact numbers
    (bool is not a rating), bounded, non-empty, else None."""
    if type(value) is not dict or not 1 <= len(value) <= MAX_CRITERIA:
        return None
    out = {}
    for key, rating in value.items():
        name = judged_id(key)
        if name is None or type(rating) not in (int, float):
            return None
        number = float(rating)
        if not math.isfinite(number) or abs(number) > MAX_RATING:
            return None
        out[name] = number
    return out


def nonneg_number(value: Any, cap: float = 1e7) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    number = float(value)
    if not math.isfinite(number) or not 0.0 <= number <= cap:
        return None
    return number


def positive_count(value: Any, cap: int = 100) -> Optional[int]:
    if type(value) is not int or not 1 <= value <= cap:
        return None
    return value


def _clean(value: Any, depth: int, budget: list) -> Any:
    budget[0] -= 1
    if budget[0] < 0 or depth > MAX_DEPTH:
        return None
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) < 10 ** 18 else None
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is str:
        return None if _bad_text(value, 100000) else value
    if type(value) in (list, tuple):
        return [_clean(v, depth + 1, budget) for v in value[:MAX_ITEMS]]
    if type(value) is dict:
        out = {}
        for key, item in list(value.items())[:MAX_ITEMS]:
            name = judged_id(key) if type(key) is str else None
            if name is None or secret_key(name):
                continue
            out[name] = _clean(item, depth + 1, budget)
        return out
    return None


def clean_item_data(value: Any) -> Optional[dict]:
    """Item data: exact dict deep-cleaned, secret keys dropped at
    any depth, evil subclasses/containers never repr, else None."""
    if type(value) is not dict:
        return None
    return _clean(value, 0, [4096])


def annotation_row_or_none(value: Any) -> Optional[dict]:
    """Stored annotation row judged on read; tampered rows skip."""
    if type(value) is not dict:
        return None
    annotator = judged_id(value.get("annotator_id"))
    ratings = judged_ratings(value.get("ratings"))
    if annotator is None or ratings is None:
        return None
    return {"annotator_id": annotator, "ratings": ratings}
