"""Correction shape judgement sole authority (correction-check).

Residual dual-engine correction surfaces (``intel.correction``
and ``correction.rules`` adapters) took tampered shapes
straight through: a container space stringified (secret
fields included) into the IPC envelope, a huge/space-bearing
space rode, an unhashable method crashed ``build_request``,
an unknown method echoed, bare-string params crashed,
secret-named params rode into the request, non-mapping
responses/errors crashed ``unwrap_response`` while container
error name/message rode repr into the raised error and
refusal params kept secret keys, transport/sidecar
exceptions echoed raw text, a garbage envelope touched the
sidecar, a non-mapping outcome crashed, and ``judge()``
bare-``dict()``ed params. Garbage now fails closed: only
bounded real text, real mappings and judged params cross;
nothing echoes. Judgement delegates to ``failure_value``
(params cleaning drops secret-named keys; true typed facts
-- booleans, counts, indices, phase labels -- survive).
Correction-rules shape judgement (rule-check) and the
experience ledger (experience-check) are not redone; the
TS cores stay the verdict authority.
"""
from __future__ import annotations
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
judged_correction_space = _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_correction_method = _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_correction_params = _failure_params_judged
from src.common.failure_value import labelled_error_parts as _labelled_error_parts
correction_error_parts = _labelled_error_parts


__all__ = [
    "correction_error_parts",
    "judged_correction_method",
    "judged_correction_params",
    "judged_correction_space",
]
