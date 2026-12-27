"""Page (pagination) shape judgement sole authority (page-check 2026-12-27).

Delegates to failure_value; no second copy of the rules.
"""
from __future__ import annotations


def judged_page_space(value):
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_page_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_page_params(value):
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def page_error_parts(error, label):
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts
