"""Page (pagination) shape judgement sole authority (page-check 2026-12-27).

Delegates to failure_value; no second copy of the rules.
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import int_in_range_or_raise


from src.common.failure_value import failure_space_or_none as _failure_space_or_none


from src.common.failure_value import failure_method_or_none as _failure_method_or_none


from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_page_space = _failure_space_or_none
judged_page_method = _failure_method_or_none
judged_page_params = _failure_params_judged


def page_error_parts(error, label):
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        if type(label) is str and label:
            parts["message"] = f"{label} core refused"
    return parts


# --- pagination-check 2026-12-27: external adapter page params ---
# True int only (bool/float/str/container never truncate-accept),
# bounded; errors neutral, never echo the value.

def per_page_or_raise(value, maximum=100):
    if type(value) is not int or type(maximum) is not int \
            or not 1 <= value <= maximum:
        raise ValueError("invalid per_page")
    return value


def page_number_or_raise(value):
    return int_in_range_or_raise(value, 1, 1_000_000, "invalid page")


def page_cursor_or_raise(value, maximum=512):
    from src.common.cursor_value import cursor_or_raise
    return cursor_or_raise(value, maximum)


def _envelope_url(value):
    # envelope-check: bidi/invisible/credential/private urls never
    # ride the page read face; relative /v1/... stays.
    if type(value) is not str or not value or len(value) > 2048:
        return ""
    import unicodedata
    if any(unicodedata.category(c) in UNSAFE_TEXT_CATEGORIES
           or ord(c) <= 32 or ord(c) == 127 for c in value):
        return ""
    if value.startswith("/") and not value.startswith("//"):
        return value
    from src.common.callback_value import webhook_url_or_none
    return webhook_url_or_none(value) or ""


def page_envelope(result):
    """List-page read face: rows/has_more/url judged.

    envelope-check: exact types only (evil dict/list/str hooks
    never run), shadow field spellings are the same field
    (exact+shadow conflict reads empty, never a fake next
    page), rows bounded, url clean (see _envelope_url).
    Non-dict result, non-list data, non-dict rows read empty;
    has_more only true True.
    """
    if type(result) is not dict:
        return [], False, ""
    from src.common.audit_value import _shadow_fields
    fields = _shadow_fields(result, ("data", "has_more", "url"))
    if fields is None:
        return [], False, ""
    data = fields.get("data")
    rows = [r for r in data[:1000] if type(r) is dict] \
        if type(data) is list else []
    return rows, fields.get("has_more") is True, \
        _envelope_url(fields.get("url"))


def stripe_page_params(limit, kwargs, base=None):
    """Stripe list params: limit 1..100 judged; kwargs may only
    carry judged starting_after/ending_before cursors, never
    override limit/filters or smuggle unknown params.
    envelope-check: exact dict, shadow cursor keys are the
    same param (conflict refuses)."""
    if kwargs is not None and type(kwargs) is not dict:
        raise ValueError("invalid page param")
    if base is not None and type(base) is not dict:
        raise ValueError("invalid page param")
    params = dict(base or {})
    params["limit"] = per_page_or_raise(limit, 100)
    if kwargs:
        from src.common.audit_value import _shadow_fields
        fields = _shadow_fields(
            kwargs, ("starting_after", "ending_before"))
        if fields is None or len(fields) != len(kwargs):
            raise ValueError("invalid page param")
        for key, value in fields.items():
            if key in params:
                raise ValueError("invalid page param")
            params[key] = page_cursor_or_raise(value)
    return params
