"""百分位唯一权威单出口（判定 TS、执行 numpy）。

全球扩展第二十三批分片 B 真替换四处手写百分位；
双引擎 241A 把判定束搬 TS 唯一权威
``sidecar/src/percentile-judgement.ts``（IPC
``stats.percentile``，global_legacy 信封，
Paperclip MIT validator 判定形，上游不复制，
enterprise/ee 不碰）：method 白名单只收
linear/higher/nearest/inverted_cdf、百分位须
0-100 有限数（空集也不掩盖非法百分位/未知
method）、样本种类门（None/字符串/bytes/映射
拒绝）、逐样本数值门（bool/字符串/None/映射
不收、数字字符串也不收）、样本有限/溢出门、
空集回 0.0、结果有限门，旧序短路。此前
Python 判定已删，本模块只做旧序分阶段探针薄
适配：method→percent→values→iter→逐样本→
plan→result，typed facts 进 IPC（种类/method
标签与 hash/eq 探针结果/有限/溢出/范围布尔/
探针错误源/样本数），样本数值原文不进 IPC
本地回填；百分位插值委托 numpy（BSD，锁
2.5.4）执行留 Python 探针（-0.0 符号与溢出
lerp 旧行为保）。核心不可用 fail-closed 上抛，
绝不本地编造判定、绝不回落手写公式（回落即
第二权威）；numpy 缺失直接 ``ImportError``。

生产调用方：observability/metrics 与
http_latency、evaluation/metrics、
pipelines/aggregation、common/scenario_sim 及
dual_engine 三适配（anomaly_thresholds/
evaluation_aggregate/task_dimensions）。
"""

from __future__ import annotations
from src.common.policy_value import NUMERIC_KIND_NAMES

import math
from typing import Any, Iterable

__all__ = ["PercentileError", "percentile"]

_METHOD_LABELS = ("linear", "higher", "nearest", "inverted_cdf")


class PercentileError(ValueError):
    """百分位契约非法（fail-closed）。"""


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.percentile_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    verdict = judge("percentile", GLOBAL_SPACE, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"percentile probe {source} failed "
            "without a captured error")
    return verdict


def _probe_number(
    phase: str, value: Any,
) -> tuple[dict[str, Any], float | None,
           dict[str, BaseException]]:
    if isinstance(value, bool):
        kind = "bool"
    elif isinstance(value, int):
        kind = "int"
    elif isinstance(value, float):
        kind = "float"
    else:
        kind = "other"
    facts: dict[str, Any] = {
        "phase": phase, "kind": kind, "float_error": None,
        "finite": None, "below_zero": None,
        "above_hundred": None, "error_source": None,
    }
    errors: dict[str, BaseException] = {}
    number: float | None = None
    if kind in NUMERIC_KIND_NAMES:
        try:
            number = float(value)
        except OverflowError:
            facts["float_error"] = "overflow"
        except TypeError as exc:
            facts["float_error"] = "type_error"
            if phase == "percent":
                errors["float_probe"] = exc
                facts["error_source"] = "float_probe"
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["float_probe"] = exc
            facts["error_source"] = "float_probe"
        else:
            facts["finite"] = math.isfinite(number)
            facts["below_zero"] = number < 0.0
            facts["above_hundred"] = number > 100.0
    return facts, number, errors


def percentile(
    values: Iterable[Any], percent: Any, *, method: str = "linear"
) -> float:
    """``values`` 的 ``percent``（0-100）百分位；空集回 0.0。

    ``method`` 为 numpy 同名插值/取秩语义（白名单四种，见模块
    docstring）。非法百分位、未知 method、非有限/非数值样本一律
    :class:`PercentileError`；numpy 缺失抛 ``ImportError`` 不回落。
    """
    label_by_value = None
    if isinstance(method, str):
        for label in _METHOD_LABELS:
            if str.__eq__(method, label):
                label_by_value = label
                break
    label_by_hash = None
    eq_claim = None
    errors: dict[str, BaseException] = {}
    try:
        method_hash = hash(method)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["method_probe"] = exc
    else:
        for label in _METHOD_LABELS:
            if hash(label) == method_hash:
                label_by_hash = label
                break
        if label_by_hash is not None \
                and label_by_value != label_by_hash:
            try:
                eq_claim = bool(label_by_hash == method)
            except BaseException as exc:  # noqa: BLE001
                errors["method_probe"] = exc
    verdict = _judge(
        {"phase": "method", "label_by_value": label_by_value,
         "label_by_hash": label_by_hash, "eq_claim": eq_claim,
         "error_source": "method_probe" if errors else None},
        errors)
    if verdict.get("action") == "raise_method":
        raise PercentileError(f"未知百分位 method：{method!r}")
    if verdict.get("action") != "continue":
        raise TypeError(
            f"percentile method verdict unexpected: "
            f"{verdict.get('action')!r}")

    facts, pct, errors = _probe_number("percent", percent)
    verdict = _judge(facts, errors)
    action = verdict.get("action")
    if action == "raise_percent_kind":
        raise PercentileError(
            f"百分位不是数值：{type(percent).__name__}")
    if action == "raise_percent_overflow":
        raise PercentileError("百分位超出 float 范围")
    if action == "raise_percent_nonfinite":
        raise PercentileError(f"百分位不是有限数：{percent!r}")
    if action == "raise_percent_range":
        raise PercentileError(f"百分位超出 0-100：{percent!r}")
    if action != "continue":
        raise TypeError(
            f"percentile percent verdict unexpected: {action!r}")

    if values is None:
        values_kind = "none"
    elif isinstance(values, str):
        values_kind = "str"
    elif isinstance(values, bytes):
        values_kind = "bytes"
    elif isinstance(values, dict):
        values_kind = "dict"
    else:
        values_kind = "other"
    verdict = _judge(
        {"phase": "values", "kind": values_kind}, {})
    if verdict.get("action") == "raise_not_sequence":
        raise PercentileError(
            f"样本不是数值序列：{type(values).__name__}")
    if verdict.get("action") != "continue":
        raise TypeError(
            f"percentile values verdict unexpected: "
            f"{verdict.get('action')!r}")

    errors = {}
    iterator: Any = None
    outcome = "ok"
    try:
        iterator = iter(values)
    except TypeError:
        outcome = "type_error"
    except BaseException as exc:  # noqa: BLE001 - TS selects
        outcome = "error"
        errors["iter_probe"] = exc
    verdict = _judge(
        {"phase": "iter", "outcome": outcome,
         "error_source": "iter_probe" if errors else None},
        errors)
    if verdict.get("action") == "raise_not_sequence":
        raise PercentileError(
            f"样本不是数值序列：{type(values).__name__}")
    if verdict.get("action") != "continue":
        raise TypeError(
            f"percentile iter verdict unexpected: "
            f"{verdict.get('action')!r}")

    samples: list[float] = []
    while True:
        errors = {}
        outcome = "ok"
        item: Any = None
        try:
            item = next(iterator)
        except StopIteration:
            outcome = "done"
        except TypeError:
            outcome = "type_error"
        except BaseException as exc:  # noqa: BLE001 - TS selects
            outcome = "error"
            errors["iter_probe"] = exc
        if outcome != "ok":
            verdict = _judge(
                {"phase": "iter", "outcome": outcome,
                 "error_source": "iter_probe" if errors else None},
                errors)
            if verdict.get("action") == "raise_not_sequence":
                raise PercentileError(
                    f"样本不是数值序列：{type(values).__name__}")
            if verdict.get("action") != "continue":
                raise TypeError(
                    f"percentile iter verdict unexpected: "
                    f"{verdict.get('action')!r}")
            break
        facts, number, errors = _probe_number("sample", item)
        verdict = _judge(facts, errors)
        action = verdict.get("action")
        if action == "raise_sample_kind":
            raise PercentileError(
                f"样本不是数值：{type(item).__name__}")
        if action == "raise_sample_overflow":
            raise PercentileError("样本超出 float 范围")
        if action == "raise_sample_nonfinite":
            raise PercentileError(f"样本不是有限数：{item!r}")
        if action == "raise_not_sequence":
            raise PercentileError(
                f"样本不是数值序列：{type(values).__name__}")
        if action != "continue" or number is None:
            raise TypeError(
                f"percentile sample verdict unexpected: {action!r}")
        samples.append(number)

    verdict = _judge(
        {"phase": "plan", "count": len(samples)}, {})
    if verdict.get("action") == "return_zero":
        return 0.0
    if verdict.get("action") != "compute":
        raise TypeError(
            f"percentile plan verdict unexpected: "
            f"{verdict.get('action')!r}")

    import numpy as np

    result = float(np.percentile(samples, pct, method=method))
    verdict = _judge(
        {"phase": "result", "finite": math.isfinite(result)}, {})
    if verdict.get("action") == "raise_result_nonfinite":
        raise PercentileError("百分位结果非有限")
    if verdict.get("action") != "continue":
        raise TypeError(
            f"percentile result verdict unexpected: "
            f"{verdict.get('action')!r}")
    return result
