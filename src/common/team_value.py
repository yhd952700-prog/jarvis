"""Team reconcile shape judgement (team-check 2026-12-27).

Single authority for team-task reconcile adapter shapes.  Legacy
rows are read fail-closed: ``apply='false'`` was truthy and really
applied, ``human_hold='false'`` read as manual override, garbage
records/pages/sample limits crashed the whole reconcile, and
container titles/space ids were str()-repr'd (secret-riding).
Flags only accept canonical True/1; text is bounded single-line.
"""
from __future__ import annotations

from typing import Any
from src.common.policy_value import mapping_or_empty
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
judged_team_space = _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_team_method = _failure_method_or_none
from src.common.policy_value import stored_flag_is_on as _stored_flag_is_on
from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_team_params = _failure_params_judged

MAX_ID = 200
MAX_TEXT = 500
MAX_ARTIFACTS = 200


def team_sample_limit(value: Any) -> int:
    from src.common.policy_value import clamped_int
    return clamped_int(value, 20, 0, 1000)


def team_text(value: Any, limit: int = MAX_TEXT) -> str:
    if type(limit) is not int:
        return ""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if len(text) > limit or any(ord(c) < 32 or ord(c) == 127 for c in text):
        return ""
    return text


def team_id(value: Any) -> str:
    text = team_text(value, MAX_ID)
    if not text or any(c.isspace() for c in text):
        return ""
    return text


team_dict = mapping_or_empty


def team_artifacts(value: Any) -> list[str]:
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value[:MAX_ARTIFACTS]:
        text = team_text(item)
        if text:
            out.append(text)
    return out


def team_total(value: Any, fallback: int) -> int:
    if type(value) is not int or value < 0:
        return fallback
    return min(value, 10**9)


team_flag = _stored_flag_is_on  # sole authority: policy_value.stored_flag_is_on (ci-other-cluster-a21)


def team_error_parts(error: Any) -> dict:
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'team summary core refused')
