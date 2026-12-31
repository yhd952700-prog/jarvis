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


__all__ = [
    "daily_error_parts",
    "judged_daily_method",
    "judged_daily_params",
    "judged_daily_space",
]


from src.common.failure_value import failure_space_or_none as judged_daily_space  # noqa: F401


from src.common.failure_value import failure_method_or_none as judged_daily_method  # noqa: F401


from src.common.failure_value import failure_params_judged as judged_daily_params  # noqa: F401


from src.common.failure_value import labelled_error_parts as daily_error_parts  # noqa: F401
