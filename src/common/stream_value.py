"""Stream shape judgement sole authority (stream-check 2026-12-27).

Residual ``model.stream`` host surfaces took tampered shapes
straight through: a non-mapping req/payload crashed, an evil dict
subclass echoed its secret from a ``get`` hook, a container
``employee_id`` stringified (secret fields included) into the
provider factory, unbounded/control-char ``model_pk`` and
``tool_call_id`` rode through, tool parameters and provider
tool_call arguments carried secret-named keys back to the
sidecar, message tool_calls were uncapped, a bare-string/dict
provider "stream" was char/key-split into fake chunks,
``supports_tool_calls="false"`` read as support, and the model
name echoed unbounded with control chars. Garbage now fails
closed: only plain mappings/lists, bounded single-line ids and
judged params (secret-named keys drop, delegating
``log_value.judged_jsonable``) cross; nothing echoes.
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.failure_value import (
    failure_multiline_text_or_empty,
    failure_text_or_empty,
)
from src.common.log_value import judged_jsonable
from src.common.policy_value import exact_dict_or_none as _exact_dict_or_none
plain_mapping_or_none = _exact_dict_or_none  # sole authority: policy_value.exact_dict_or_none (ci-other-cluster-a21)

__all__ = [
    "plain_list_or_none",
    "plain_mapping_or_none",
    "stream_description_or_empty",
    "stream_id_or_none",
    "stream_model_or_empty",
    "stream_params_or_none",
    "stream_token_iterable",
    "judged_multistep_continue",
    "multistep_may_continue",
]

_MAX_ID_CHARS = 256
_MAX_MODEL_CHARS = 256
_MAX_DESCRIPTION_CHARS = 4000




def plain_list_or_none(value: Any) -> Optional[list]:
    return value if type(value) is list else None


def stream_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-token id (employee/model_pk/tool_call/tool)."""
    text = failure_text_or_empty(value, _MAX_ID_CHARS)
    if not text or any(c.isspace() for c in text):
        return None
    return text


def stream_model_or_empty(value: Any) -> str:
    return failure_text_or_empty(value, _MAX_MODEL_CHARS)


def stream_description_or_empty(value: Any) -> str:
    return failure_multiline_text_or_empty(
        value, _MAX_DESCRIPTION_CHARS)


def stream_params_or_none(value: Any) -> Optional[dict]:
    """Plain mapping params/arguments, secret-named keys dropped."""
    if type(value) is not dict:
        return None
    cleaned = judged_jsonable(value)
    return cleaned if type(cleaned) is dict else None


def stream_token_iterable(value: Any) -> bool:
    """A real token iterable; bare str/bytes/dict never char-split."""
    if isinstance(value, (str, bytes, bytearray, dict)) or value is None:
        return False
    return hasattr(value, "__iter__")


# Vercel AI SDK audit (20261229, Apache-2.0, design learned, no
# code taken): multi-step tool loops are governed by an explicit
# stop condition (stopWhen: step count / named tool / predicate).
# The trap is the default: with tools but no stop condition the
# generation stops after the tool step and the answer is empty.
# Jarvis therefore refuses an unbounded/absent stop condition
# instead of guessing one, caps steps, and names every stop.
MAX_MULTISTEP_STEPS = 20


def judged_multistep_continue(*, steps_done, max_steps,
                              pending_tool_calls, stop_tool_hit):
    if type(steps_done) is not int or steps_done < 0:
        return None
    if type(pending_tool_calls) is not int or pending_tool_calls < 0:
        return None
    if type(stop_tool_hit) is not bool:
        return None
    if max_steps is None:
        return "refuse_no_stop_condition"
    if type(max_steps) is not int \
            or not 1 <= max_steps <= MAX_MULTISTEP_STEPS:
        return None
    if stop_tool_hit:
        return "stop_named_tool"
    if pending_tool_calls == 0:
        return "stop_natural"
    if steps_done >= max_steps:
        return "stop_step_limit"
    return "continue"


def multistep_may_continue(**kwargs) -> bool:
    return judged_multistep_continue(**kwargs) == "continue"
