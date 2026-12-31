"""Candidate shape judgement sole authority (candidate-check 20261226,
pick-check 20261227, candidate-check-c 20261227 residual).

Model-pick candidates read caller/stored shapes where a wrong reading
turns auto-pick on from the string "false", splits a bare candidate
string into single characters, rides a container model id/name into
the pick reason as a repr, picks an identity-less candidate at a
negative price, or rides extra secret keys through the pool. Shapes
only, fail-closed; which candidate wins stays with the TS model-pick
core. Labels delegate catalog_value.
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES
import math
import unicodedata
from pathlib import Path, PosixPath, WindowsPath
from typing import Any, Optional
from src.common.catalog_value import label_or_none
from src.common.redaction import contains_secret
from src.common.policy_value import stored_flag_is_on as _stored_flag_is_on
from src.common.policy_value import true_bool as _true_bool
enabled_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)
stored_enabled = _stored_flag_is_on  # sole authority: policy_value.stored_flag_is_on (ci-other-cluster-a21)

MAX_CANDIDATES = 256
MAX_SCAN = 65_536
MAX_PRICE = 1_000_000.0
MAX_TEXT = 200_000
_PRICE_SOURCES = ("registry", "catalog_proxy", "unknown")






def _invisible(text: str) -> bool:
    # pick-check-c: Zl/Zp line/paragraph separators, CGJ and
    # variation selectors are invisible identity/path dressing
    # label_or_none's C-category check misses (Zl/Zp are Z, CGJ
    # is Mn, VS are Mn); they must not ride into pick reasons,
    # responses or settings paths.
    for ch in text:
        if unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES \
                or ch == "\u034f" or "\ufe00" <= ch <= "\ufe0f" \
                or "\U000e0100" <= ch <= "\U000e01ef":
            return True
    return False


def path_or_none(value: Any) -> Optional[str]:
    # pick-check-b: pathlib.Path() is a PosixPath/WindowsPath, so
    # the old exact-Path check rejected every real Path; subclasses
    # stay rejected so __str__/__fspath__ hooks never run.
    if type(value) in (Path, PosixPath, WindowsPath):
        value = str(value)
    if type(value) is not str or not value or len(value) > 4096:
        return None
    # candidate-check-c: surrogates crash utf-8 path handling and
    # C1 controls ride into logs; both read invalid, never crash.
    if any(ord(ch) < 32 or 127 <= ord(ch) <= 159
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None
    # pick-check-c: a secret-shaped or bidi/invisible path segment
    # must not ride into settings errors/logs.
    if _invisible(value) or contains_secret(value):
        return None
    return value


def text_or_empty(value: Any) -> str:
    if type(value) is not str:
        return ""
    # pick-check-c: lone surrogates crash utf-8 handling
    # downstream; neutralise them, keep the rest of the text.
    return "".join(
        " " if 0xD800 <= ord(ch) <= 0xDFFF else ch
        for ch in value[:MAX_TEXT])


def price_or_none(value: Any) -> Optional[float]:
    """Exact finite non-negative price; garbage reads unknown."""
    if type(value) not in (int, float):
        return None
    # candidate-check: a huge int overflows float() and an
    # astronomical price distorts cheapest/reference/savings;
    # both read unknown, never crash or fake a price.
    if value < 0 or value > MAX_PRICE:
        return None
    price = float(value)
    if not math.isfinite(price):
        return None
    return price


def judged_candidate(value: Any) -> Optional[dict]:
    if type(value) is not dict:
        return None
    model_id = value.get("model_id")
    model_name = value.get("model_name")
    if type(model_id) is not str or type(model_name) is not str:
        return None
    # pick-check-c: raw length first -- a megabyte of padding
    # must not be strip/NFC-scanned before the label bound.
    if len(model_id) > 1024 or len(model_name) > 1024:
        return None
    if _invisible(model_id) or _invisible(model_name):
        return None
    model_id = label_or_none(model_id)
    model_name = label_or_none(model_name)
    if model_id is None or model_name is None:
        return None
    # candidate-check-c: a secret-shaped id/name must never ride
    # into the pick reason / response as a model identity.
    if contains_secret(model_id) or contains_secret(model_name):
        return None
    source = value.get("price_source")
    price = price_or_none(value.get("price_per_1k_tokens"))
    # exact text only: an evil str __eq__ must not crash the
    # judgement or ride an arbitrary source through the pool.
    # pick-check-c: an unpriced row must not claim a registry /
    # catalog price source it does not have.
    judged_source = source if type(source) is str \
        and source in _PRICE_SOURCES else "unknown"
    if price is None:
        judged_source = "unknown"
    return {
        "model_id": model_id,
        "model_name": model_name,
        "price_per_1k_tokens": price,
        "price_source": judged_source,
    }


def judged_pool(value: Any) -> list:
    if type(value) not in (list, tuple):
        return []
    out: list = []
    seen: dict = {}
    for item in value[:MAX_SCAN]:
        candidate = judged_candidate(item)
        if candidate is None:
            continue
        prior = seen.get(candidate["model_id"])
        if prior is not None:
            # pick-check-b: an unpriced first row must not block a
            # later priced row for the same model (the pool would
            # read unpriced and skip the cheapest judgement); the
            # first priced row wins, position is kept.
            prior_price = out[prior]["price_per_1k_tokens"]
            new_price = candidate["price_per_1k_tokens"]
            # pick-check-c: a dearer first row must not block a
            # cheaper later row for the same model either; the
            # cheapest priced row wins, position is kept.
            if new_price is not None and (
                    prior_price is None or new_price < prior_price):
                out[prior] = candidate
            continue
        if len(out) >= MAX_CANDIDATES:
            break
        seen[candidate["model_id"]] = len(out)
        out.append(candidate)
    return out


__all__ = ["MAX_CANDIDATES", "MAX_SCAN", "MAX_PRICE", "enabled_flag", "stored_enabled",
           "path_or_none", "text_or_empty", "price_or_none",
           "judged_candidate", "judged_pool"]
