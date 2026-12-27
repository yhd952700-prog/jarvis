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
