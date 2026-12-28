"""Billing (cost metering) judgement shapes; sole authority.

billing-check 2026-12-27: the cost metering dual-engine
adapter stringified a container space (secret fields
included) into the IPC envelope and let a huge space ride,
crashed on an unhashable method, echoed an unknown method,
crashed on bare-string params, let secret params ride,
crashed or echoed container repr on a non-mapping
response/error, kept secret keys in refusal params, echoed
transport/sidecar exceptions raw, let a garbage envelope
reach sidecar param handling, crashed on a non-mapping
outcome, and judge() bare-dict()ed params. Garbage now
fails closed; judgement delegates to failure_value (params
cleaning drops secret-named keys; true typed facts --
booleans, counts, status labels -- survive) and model/bot
identity delegates to usage_value. Price table/economy
(usage-check), CostOptimizer (cost-check) and budget
surfaces are not redone.
"""
from __future__ import annotations

# billing-check-c 2026-12-27: evil-eq gate/pricing shapes
# rode raw, evil str strip forged identity, secret-shaped
# space/identity/params/error text rode, an evil method
# container admitted unknown methods. Exact shapes only;
# secret shape delegates to session_value (bounded scan).


def _unsafe_text(value) -> bool:
    # metering-check-b: surrogate/bidi/control text rode
    # identity, space, refusal, error and params faces.
    if type(value) is not str:
        return False
    import unicodedata
    return any(
        unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp")
        and ch not in "\n\r\t" for ch in value)


def _secret_shaped(value) -> bool:
    from src.common.session_value import secret_shaped_text
    return type(value) is str and secret_shaped_text(value)


def _drop_secret_values(value):
    """Copy with secret-shaped strings/keys dropped."""
    if type(value) is dict:
        return {key: _drop_secret_values(item)
                for key, item in value.items()
                if not _secret_shaped(key)
                and not _unsafe_text(key)
                and not _secret_shaped(item)
                and not _unsafe_text(item)}
    if type(value) is list:
        return [_drop_secret_values(item) for item in value
                if not _secret_shaped(item)
                and not _unsafe_text(item)]
    return value


def billing_exception_name(exc) -> str:
    """Judged exception class name; secret/garbage neutral."""
    name = type(exc).__name__
    if type(name) is str and 1 <= len(name) <= 128 \
            and name.isidentifier() \
            and not _secret_shaped(name):
        return name
    return "Error"


def billing_refusal_text(value, limit=2000):
    """Exact bounded non-secret refusal text or empty."""
    if type(value) is not str or type(limit) is not int \
            or not 0 <= limit <= 100000 or len(value) > limit \
            or _secret_shaped(value) or _unsafe_text(value):
        return ""
    return value


def judged_billing_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    space = failure_space_or_none(value)
    return None if space is None or _secret_shaped(space) \
        or _unsafe_text(space) else space


def judged_billing_method(value, methods):
    """Exact method from an exact method table only."""
    if type(value) is not str or len(value) > 128 \
            or type(methods) not in (tuple, frozenset, set) \
            or len(methods) > 1000:
        return None
    for method in methods:
        if type(method) is str and method == value:
            return method
    return None


def judged_billing_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    params = failure_params_or_none(value)
    return None if params is None \
        else _drop_secret_values(params)


def billing_error_parts(error, label: str) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    for field, neutral in (("name", "Error"),
                           ("message",
                            "model failure core refused"),
                           ("reason", None)):
        if _secret_shaped(parts.get(field)) \
                or _unsafe_text(parts.get(field)):
            parts[field] = neutral
    if type(parts.get("params")) is dict:
        parts["params"] = _drop_secret_values(parts["params"])
    if parts["message"] == "model failure core refused":
        judged = billing_refusal_text(label, 128).strip()
        parts["message"] = \
            f"{judged or 'billing'} core refused"
    return parts


def judged_billing_identity(value):
    """Bot/model identity for a metering write; garbage None."""
    if type(value) is not str or len(value) > 512 \
            or _unsafe_text(value) \
            or _secret_shaped(value.strip()):
        return None
    from src.common.usage_value import usage_model_or_none
    name = usage_model_or_none(value)
    return None if name is None or _secret_shaped(name) \
        or _unsafe_text(name) else name


# --- metering-check 2026-12-27: write/read faces ---
# Bool/float/huge tokens wrote mock usage, a tampered gate
# failure/tokens verdict wrote anyway, cap-fuse status rode
# raw (secret container, NaN cost, "false" capped), a
# container bot_id stringified into the reply, and a
# tampered error_source echoed. All judged here, delegating
# token counts to cost_value and amounts to money_amount.

METERING_ERROR_SOURCES = frozenset({
    "tin_cmp", "tout_cmp", "model", "tin_int", "tout_int",
    "actual_model", "baseline_model", "actual_float",
    "baseline_float", "bot_id_get", "capped_get",
    "capped_truthy", "warning_get", "warning_truthy",
    "cap_usd_get", "cost_get", "cost_complete_get",
    "unknown_models_get", "unknown_models_truthy",
    "usage_ratio_get", "cost_complete_again_get",
    "cost_complete_again_truthy",
})


def judged_metering_tokens(value):
    """Write-face token count; garbage None, never bool/float."""
    if type(value) is not int:
        return None
    from src.common.cost_value import cost_tokens_or_none
    return cost_tokens_or_none(value)


def judged_metering_verdict_tokens(value):
    """TS verdict token count (canonical decimal string/int)."""
    if type(value) is str:
        import re

        if not re.fullmatch(r"\d{1,19}", value):
            return None
        value = int(value)
    return judged_metering_tokens(value)


def metering_gate_failure(outcome):
    """Known gate failure or None; tampered verdict raises.

    Only the TS core's real shapes pass: failure in
    (None, "disabled", "negative"), ok true when no
    failure. Anything else fails closed, zero write.
    """
    if type(outcome) is not dict:
        raise RuntimeError("cost metering verdict malformed")
    failure = dict.get(outcome, "failure")
    if failure is not None and not (
            type(failure) is str
            and failure in ("disabled", "negative")):
        raise RuntimeError("cost metering verdict malformed")
    if failure is None and dict.get(outcome, "ok") is not True:
        raise RuntimeError("cost metering verdict malformed")
    return failure


def judged_metering_amount(value):
    """Finite nonnegative cap/cost amount; garbage None."""
    if type(value) not in (int, float, str) \
            or (type(value) is str and len(value) > 64):
        return None
    from src.common.money_amount import finite_nonnegative
    return finite_nonnegative(value)


def judged_metering_ratio(value):
    amount = judged_metering_amount(value)
    if amount is None or amount > 1e12:
        return None
    return amount


def judged_metering_models(value):
    """Unknown-model list: plain list of judged identities."""
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value[:100]:
        judged = judged_billing_identity(item)
        if judged is not None and judged not in out:
            out.append(judged)
    return out


def judged_pricing_status(value):
    """Only the core's two statuses; tampered reads unknown."""
    return value if type(value) is str and value in (
        "priced", "unknown_price") else "unknown_price"


def judged_metering_flag(value):
    """Status flag via bool_value: 1/True on, "false"/2 off."""
    from src.common.bool_value import parse_bool
    return parse_bool(value, False)
