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


# --- pagination-check 2026-12-27: external adapter page params ---
# True int only (bool/float/str/container never truncate-accept),
# bounded; errors neutral, never echo the value.

def per_page_or_raise(value, maximum=100):
    if isinstance(value, bool) or not isinstance(value, int) \
            or not 1 <= value <= maximum:
        raise ValueError("invalid per_page")
    return value


def page_number_or_raise(value):
    if isinstance(value, bool) or not isinstance(value, int) \
            or not 1 <= value <= 1_000_000:
        raise ValueError("invalid page")
    return value


def page_cursor_or_raise(value, maximum=512):
    if not isinstance(value, str) or not value \
            or len(value) > maximum \
            or any(ord(c) <= 32 or ord(c) == 127 for c in value):
        raise ValueError("invalid cursor")
    return value


def page_envelope(result):
    """List-page read face: rows/has_more/url judged.

    Non-dict result, non-list data, non-dict rows read empty;
    has_more only true True (``"false"``/1 never fake a next
    page); url only bounded clean text.
    """
    if not isinstance(result, dict):
        return [], False, ""
    data = result.get("data")
    rows = [r for r in data if isinstance(r, dict)] \
        if isinstance(data, list) else []
    url = result.get("url")
    if not isinstance(url, str) or len(url) > 2048 \
            or any(ord(c) <= 32 or ord(c) == 127 for c in url):
        url = ""
    return rows, result.get("has_more") is True, url


def stripe_page_params(limit, kwargs, base=None):
    """Stripe list params: limit 1..100 judged; kwargs may only
    carry judged starting_after/ending_before cursors, never
    override limit/filters or smuggle unknown params."""
    params = dict(base or {})
    params["limit"] = per_page_or_raise(limit, 100)
    for key, value in (kwargs or {}).items():
        if key not in ("starting_after", "ending_before") \
                or key in params:
            raise ValueError("invalid page param")
        params[key] = page_cursor_or_raise(value)
    return params
