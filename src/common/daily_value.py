"""Daily shape judgement sole authority (daily-check 20261227).

Daily-brief / daily-run / morning-briefing dual-engine contract
residuals took tampered shapes straight through: a container
space stringified (secret fields included) into the IPC
envelope, an unhashable method crashed ``build_request``,
unknown methods echoed, bare-string params crashed, secret
params rode, non-mapping responses/errors crashed
``unwrap_response`` while container error name/message and
refusal params rode repr, transport/sidecar exceptions echoed
raw, garbage envelopes rode IPC and a non-mapping sidecar
outcome crashed. Judgement delegates to ``failure_value``;
garbage fails closed, nothing echoes. Daily-summary
(summary-check-b) is not redone.
"""
from __future__ import annotations
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
judged_daily_space = _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_daily_method = _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_daily_params = _failure_params_judged
from src.common.failure_value import labelled_error_parts as _labelled_error_parts
daily_error_parts = _labelled_error_parts


__all__ = [
    "daily_error_parts",
    "judged_daily_method",
    "judged_daily_params",
    "judged_daily_space",
]
