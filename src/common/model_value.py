"""Model registry shape judgement (model-check 20261227).

Sole authority; text delegates catalog_value, money delegates
money_amount.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Optional

from src.common.catalog_value import label_or_empty, label_or_none
from src.common.money_amount import finite_nonnegative

REGISTRY_STATUSES = ("active", "deprecated", "disabled")


def model_id_or_none(v: Any) -> Optional[str]:
    return label_or_none(v, 500)


def model_label_or_none(v: Any) -> Optional[str]:
    return label_or_none(v, 500)


def model_status_or_active(v: Any) -> str:
    x = label_or_none(v, 50)
    return x if x in REGISTRY_STATUSES else "active"


def model_status_or_none(v: Any) -> Optional[str]:
    x = label_or_none(v, 50)
    return x if x in REGISTRY_STATUSES else None


def model_owner_or_none(v: Any) -> Optional[str]:
    return label_or_none(v, 500)


def model_version_or_default(v: Any) -> str:
    return label_or_none(v, 100) or "1.0.0"


def model_datetime_or_none(v: Any) -> Optional[datetime]:
    if not isinstance(v, str) or len(v) > 100:
        return None
    try:
        return datetime.fromisoformat(v.strip()).replace(
            tzinfo=timezone.utc)
    except ValueError:
        return None


def model_cost_or_default(v: Any, default: float) -> float:
    x = finite_nonnegative(v)
    return default if x is None else x


def model_tags_or_empty(v: Any) -> list:
    if isinstance(v, str):
        x = label_or_none(v, 200)
        return [x] if x else []
    if not isinstance(v, (list, tuple, set)):
        return []
    return [x for x in (label_or_none(i, 200) for i in list(v)[:100]) if x]


def model_benchmarks_or_empty(v: Any) -> dict:
    if not isinstance(v, dict):
        return {}
    out = {}
    for k, i in list(v.items())[:100]:
        x = label_or_none(k, 200)
        if x and not isinstance(i, bool) \
                and isinstance(i, (int, float)) and math.isfinite(i):
            out[x] = float(i)
    return out


def model_text_or_empty(v: Any) -> str:
    return label_or_empty(v, 2000)


def judged_model_space(value: Any) -> Optional[str]:
    """双引擎 model-pick 信封 Space：有界单 token，垃圾读 None。"""
    from src.common.failure_value import failure_space_or_none

    return failure_space_or_none(value)


def judged_model_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def judged_model_params(value: Any) -> Optional[dict]:
    """真映射 params，secret 键丢弃；裸串/容器读 None。"""
    from src.common.failure_value import failure_params_or_none

    return failure_params_or_none(value)


def model_error_parts(error: Any, label: str) -> dict:
    """判定错误部件；中性标签，容器不 repr 骑行。"""
    from src.common.failure_value import failure_error_parts

    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = label
    return parts


# ─── model-pick verdict 回填判定（续批 c） ────────────────────
# TS 核心是选型唯一判定权威；这里只认 TS 真发精确形状且与
# staged price facts 精确对账的 verdict，垃圾中性拒绝
# （调用方 fail-closed，绝不编造选型）。

_PICK_KEYS = frozenset({
    "difficulty", "empty", "picked_index", "picked_is_reference",
    "reference_index", "reason_kind", "savings", "price_known",
    "note_kind", "error", "error_stage",
})
_FACT_KEYS = frozenset({"present", "error", "kind", "value", "get_error"})
_MAX_CANDIDATES = 10000


def _price_fact_or_none(fact: Any) -> Optional[dict]:
    if type(fact) is not dict or set(fact) != _FACT_KEYS:
        return None
    if type(fact["present"]) is not bool \
            or type(fact["get_error"]) is not bool:
        return None
    error = fact["error"]
    if error is not None and (type(error) is not str or len(error) > 100):
        return None
    kind = fact["kind"]
    if kind not in ("finite", "nan", "inf", "-inf"):
        return None
    value = fact["value"]
    if kind == "finite" and fact["present"] and not error:
        if type(value) not in (int, float) or not math.isfinite(value):
            return None
    elif value is not None:
        return None
    return fact


def _fact_value(fact: dict) -> float:
    kind = fact["kind"]
    if kind == "nan":
        return math.nan
    if kind == "inf":
        return math.inf
    if kind == "-inf":
        return -math.inf
    return float(fact["value"])


def _facts_or_none(candidates: Any) -> Optional[list]:
    if type(candidates) is not list or len(candidates) > _MAX_CANDIDATES:
        return None
    facts = [_price_fact_or_none(c) for c in candidates]
    return facts if all(f is not None for f in facts) else None


def _expected_reference(facts: list) -> dict:
    for fact in facts:
        if fact["get_error"]:
            return {"reference_index": None, "error": "AttributeError"}
    best, best_value = -1, 0.0
    for i, fact in enumerate(facts):
        if not fact["present"]:
            continue
        if fact["error"]:
            return {"reference_index": None, "error": fact["error"]}
        value = _fact_value(fact)
        if best == -1 or value > best_value:
            best, best_value = i, value
    if best != -1:
        return {"reference_index": best, "error": None}
    return {"reference_index": 0 if facts else None, "error": None}


def reference_verdict_or_none(verdict: Any, candidates: Any) -> Optional[dict]:
    """reference verdict 精确对账；垃圾读 None。"""
    facts = _facts_or_none(candidates)
    if facts is None or type(verdict) is not dict \
            or set(verdict) != {"reference_index", "error"}:
        return None
    expected = _expected_reference(facts)
    index = verdict["reference_index"]
    if index is not None and type(index) is not int:
        return None
    if index != expected["reference_index"] \
            or verdict["error"] != expected["error"]:
        return None
    return expected


def _num_fact(value: float) -> dict:
    if math.isnan(value):
        return {"kind": "nan", "value": None, "neg_zero": False}
    if math.isinf(value):
        return {"kind": "inf" if value > 0 else "-inf",
                "value": None, "neg_zero": False}
    return {"kind": "finite", "value": 0 if value == 0 else value,
            "neg_zero": math.copysign(1.0, value) < 0}


def _expected_pick(difficulty: str, tokens: int, facts: list,
                   reference: Optional[dict]) -> dict:
    diff = "hard" if difficulty == "pinned" else difficulty
    base = {
        "difficulty": diff, "empty": False, "picked_index": None,
        "picked_is_reference": False, "reference_index": None,
        "reason_kind": "empty", "savings": None, "price_known": False,
        "note_kind": "empty", "error": None, "error_stage": None,
    }
    if not facts:
        return {**base, "empty": True}
    if reference is None:
        reference = facts[0]
        base["reference_index"] = 0
    if diff == "light":
        for fact in facts:
            if fact["get_error"]:
                return {**base, "error": "AttributeError",
                        "error_stage": "selection"}
        best, best_value = -1, 0.0
        for i, fact in enumerate(facts):
            if not fact["present"]:
                continue
            if fact["error"]:
                return {**base, "error": fact["error"],
                        "error_stage": "selection"}
            value = _fact_value(fact)
            if best == -1 or value < best_value:
                best, best_value = i, value
        if best != -1:
            base["picked_index"] = best
            base["reason_kind"] = "light_cheapest"
            picked = facts[best]
        else:
            base["picked_index"] = 0
            base["reason_kind"] = "light_unpriced"
            picked = facts[0]
    else:
        base["picked_is_reference"] = True
        base["reason_kind"] = "hard_reference"
        picked = reference
    if not reference["present"] or not picked["present"]:
        base["note_kind"] = ("missing_reference"
                             if not reference["present"]
                             else "missing_picked")
        return base
    if reference["error"]:
        return {**base, "error": reference["error"],
                "error_stage": "savings"}
    if picked["error"]:
        return {**base, "error": picked["error"], "error_stage": "savings"}
    savings = round(
        (_fact_value(reference) - _fact_value(picked)) * tokens / 1000.0, 6)
    base["savings"] = _num_fact(savings)
    base["price_known"] = True
    base["note_kind"] = "none"
    return base


def pick_verdict_or_none(verdict: Any, *, difficulty: Any,
                         estimated_tokens: Any, candidates: Any,
                         reference: Any) -> Optional[dict]:
    """pick verdict 精确对账；垃圾读 None。"""
    facts = _facts_or_none(candidates)
    if facts is None or type(difficulty) is not str \
            or len(difficulty) > 100:
        return None
    if type(estimated_tokens) is not int \
            or not 0 <= estimated_tokens <= 10 ** 12:
        return None
    if reference is not None:
        reference = _price_fact_or_none(reference)
        if reference is None:
            return None
    if type(verdict) is not dict or set(verdict) != _PICK_KEYS:
        return None
    expected = _expected_pick(difficulty, estimated_tokens, facts, reference)
    for key, want in expected.items():
        got = verdict[key]
        if key == "savings":
            if want is None:
                if got is not None:
                    return None
                continue
            if type(got) is not dict \
                    or set(got) != {"kind", "value", "neg_zero"}:
                return None
            if got["kind"] != want["kind"] \
                    or got["neg_zero"] is not want["neg_zero"]:
                return None
            value = got["value"]
            if want["value"] is None:
                if value is not None:
                    return None
            elif type(value) not in (int, float) or value != want["value"]:
                return None
        elif type(want) is bool:
            if got is not want:
                return None
        elif got != want or (want is not None
                             and type(got) is not type(want)):
            return None
    return expected
