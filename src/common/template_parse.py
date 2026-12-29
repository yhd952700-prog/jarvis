"""Template field extraction via parse (MIT).

Single exit point: reverse-format field extraction from log/text
lines (``parse()`` is the opposite of ``format()``) delegates to the
mature ``parse`` library (MIT, Copyright (c) 2012-2019 Richard
Jones) instead of hand-written regex field scraping. Verified by
real install/run 2026-12-29 (1.22.4, isolated venv: Chinese named
template with typed int/float fields, positional fields).
Shape judgement stays with ``parse_value``, duration text with
``duration_parse``, dates with ``date_parse``; this module only
extracts fields from a caller-supplied template. Fail-closed:
missing library, garbage template/text, or no match -> None,
never a fabricated field.
"""
from __future__ import annotations

from typing import Optional


def _valid(template: object, text: object) -> bool:
    return (
        isinstance(template, str)
        and bool(template.strip())
        and isinstance(text, str)
        and bool(text)
    )


def extract_fields(template: object, text: object) -> Optional[dict]:
    """Named template -> dict, e.g. '订单 {id:d}' + '订单 42' -> {'id': 42}."""
    if not _valid(template, text):
        return None
    try:
        from parse import parse

        result = parse(template, text)
    except Exception:
        return None
    if result is None or not result.named:
        return None
    return dict(result.named)


def extract_positional(template: object, text: object) -> Optional[tuple]:
    """Positional template -> tuple, e.g. '{} {}' + 'a b' -> ('a', 'b')."""
    if not _valid(template, text):
        return None
    try:
        from parse import parse

        result = parse(template, text)
    except Exception:
        return None
    if result is None or not result.fixed:
        return None
    return tuple(result.fixed)
