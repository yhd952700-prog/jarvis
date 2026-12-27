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


def judged_billing_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_billing_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_billing_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def billing_error_parts(error, label: str) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts


def judged_billing_identity(value):
    """Bot/model identity for a metering write; garbage None."""
    from src.common.usage_value import usage_model_or_none
    return usage_model_or_none(value)
