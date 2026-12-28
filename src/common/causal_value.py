"""Causal/scenario shape judgement sole authority (causal-check).

Residual surfaces after worldmodel-check: the causal/sandbox
adapter trusted the TS verdict shape (``identifiable="false"``
read True via ``bool()``, ``reasons="oops"`` split into
characters, a short ``state_bits`` crashed rendering), the
space identity rode unstripped, and ``scenario_sim`` (the
worldmodel-check registered remainder) ``str()``-ified list
option names into identities, crashed on ``defect_rate=1``
(Beta b=0) and on overflow (OverflowError / PercentileError
escaping the gateway's ScenarioError handling as a 500),
accepted unbounded option counts (sidecar body limit) and
seeds, gave tied cheapest options 100/0, and
``result_to_dict`` rode NaN/inf/probability garbage verbatim.

Judgement itself stays where it was: causal/sandbox verdicts
with the TS causal-world core, scenario validation steps with
the TS scenario-validation core, sampling with numpy.  This
module only judges shapes.  Identity names delegate to
``worldmodel_value``, bounded text to ``policy_value``.
"""
from __future__ import annotations

import math
from typing import Any, List, Optional

from src.common.policy_value import single_line_text
from src.common.worldmodel_value import (
    finite_state_or_none, name_or_none)

MAX_SCENARIO_OPTIONS = 64
MAX_SCENARIO_NAME_CHARS = 128
MAX_SEED = 2 ** 63 - 1
MAX_VOLATILITY = 10.0

CAUSAL_ACTIONS = frozenset({
    "proceed", "raise", "verdict", "refuse_edge_pair",
    "refuse_edges_list", "refuse_finite", "refuse_initial",
    "refuse_name", "refuse_negative", "refuse_number",
    "refuse_sample", "refuse_space", "refuse_step",
    "refuse_transitions", "refuse_unknown_key",
})


def verdict_or_none(value: Any) -> Optional[dict]:
    """TS verdict envelope: dict with a known action only.

    An unknown action previously fell through every phase
    check and read as proceed."""
    if not isinstance(value, dict):
        return None
    if value.get("action") not in CAUSAL_ACTIONS:
        return None
    return value


def causal_final_or_none(value: Any) -> Optional[dict]:
    """Causal final verdict fields, consistency included.

    ``identifiable`` must be a real bool and exactly
    "no reasons"; reasons are bounded single-line strings,
    never a bare string split into characters."""
    if not isinstance(value, dict):
        return None
    identifiable = value.get("identifiable")
    reasons = value.get("reasons")
    trigger = value.get("library_trigger")
    if not isinstance(identifiable, bool):
        return None
    if not isinstance(reasons, list) or len(reasons) > 16:
        return None
    cleaned = []
    for reason in reasons:
        name = name_or_none(reason, 64)
        if name is None:
            return None
        cleaned.append(name)
    if identifiable != (not cleaned):
        return None
    if not isinstance(trigger, str) or not trigger.strip():
        return None
    return {"identifiable": identifiable, "reasons": cleaned,
            "library_trigger": single_line_text(trigger, 200)}


def sandbox_final_or_none(value: Any) -> Optional[dict]:
    """Sandbox final verdict: honest kind, never a world model."""
    if not isinstance(value, dict):
        return None
    if value.get("kind") != "deterministic_sandbox":
        return None
    if value.get("is_world_model") is not False:
        return None
    return {"kind": "deterministic_sandbox",
            "is_world_model": False}


def state_bits_or_none(value: Any,
                       expected: int) -> Optional[List[str]]:
    """TS state bit patterns: exact length, finite values.

    A short list previously crashed rendering with IndexError
    after the verdict had been trusted."""
    if not isinstance(value, list) or len(value) != expected:
        return None
    if finite_state_or_none(value) is None:
        return None
    return list(value)


def scenario_name_or_none(value: Any) -> Optional[str]:
    """Scenario option identity: bounded single-line string.

    ``str(['evil'])`` previously became the option name."""
    return name_or_none(value, MAX_SCENARIO_NAME_CHARS)


def _finite_nonneg(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    if not math.isfinite(number) or number < 0:
        return None
    return number


def scenario_result_or_none(value: Any) -> Optional[dict]:
    """Scenario result row: finite, ordered, probabilities in
    [0, 1].  Garbage previously rode into gateway JSON."""
    name = scenario_name_or_none(getattr(value, "name", None))
    if name is None:
        return None
    fields = {}
    for field in ("cost_p10", "cost_p50", "cost_p90",
                  "cost_mean", "risk_spread"):
        number = _finite_nonneg(getattr(value, field, None))
        if number is None:
            return None
        fields[field] = number
    if not fields["cost_p10"] <= fields["cost_p50"] \
            <= fields["cost_p90"]:
        return None
    for field in ("prob_cheapest", "prob_on_time"):
        raw = getattr(value, field, None)
        if raw is None and field == "prob_on_time":
            fields[field] = None
            continue
        number = _finite_nonneg(raw)
        if number is None or number > 1:
            return None
        fields[field] = number
    return {"name": name, **fields}
