"""情景推演唯一权威单出口（委托 numpy 蒙特卡洛）。

V3-V10 下一档 D（推演模拟，Hughes 2026-12-19 令）：此前仓库无
情景推演面——报价/选供应商只能比静态单价，汇率波动、次品返工、
交期不确定全靠拍脑袋；预测已有 ``src.common.forecast``（TS 双引擎
最小二乘）与百分位 ``src.common.percentile`` 唯一权威，本模块不
造第二预测/百分位，只补蒙特卡洛情景对比。

推演委托 numpy（BSD，锁 2.5.4，pyproject 直接声明已在位，与
percentile 同底座）``Generator`` 为唯一权威：每方案抽样
``trials`` 次，单价按对数正态波动（volatility=相对标准差）、
次品率按 Beta 分布抽样（均值=defect_rate，浓度固定 50）、交期
按正态抽样（下限钳 0）；总成本 = 数量×单价×(1+次品率)+固定费。
输出每方案成本 p10/p50/p90（经 percentile 单出口）、均值、
成为最便宜的概率、交期达标概率（给了 deadline 时）与风险分
（p90/p50 相对展宽，越大越险）。同 seed 结果逐字可复现。

fail-closed：方案为空/重名、数值非有限/bool/负成本、次品率
不在 [0,1]、trials 非正整数或超上限，一律 :class:`ScenarioError`；
校验判定唯一权威是 TS 核心
``sidecar/src/scenario-validation-judgement.ts``（IPC
``scenario.validation``，dual-engine 139A），本模块只提取 typed
step facts 并本地回填，核心不可用不推演；
numpy 缺失抛 ``ImportError`` 不回落手写抽样（回落即第二权威）。
推演只给对比与风险，不替 Hughes 做决定、不自动下单。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

from .causal_value import (
    MAX_SCENARIO_OPTIONS, MAX_SEED, MAX_VOLATILITY,
    scenario_name_or_none,
    scenario_result_or_none)
from .percentile import percentile

__all__ = ["ScenarioError", "ScenarioOption", "ScenarioResult",
           "simulate_scenarios"]

_MAX_TRIALS = 200_000
_BETA_CONCENTRATION = 50.0


class ScenarioError(ValueError):
    """推演契约非法（fail-closed）。"""


@dataclass(frozen=True)
class ScenarioOption:
    name: str
    unit_cost: float
    quantity: float = 1.0
    fixed_cost: float = 0.0
    lead_days: float = 0.0
    lead_std_days: float = 0.0
    defect_rate: float = 0.0
    volatility: float = 0.0  # 单价相对波动（0=价格锁定）


@dataclass(frozen=True)
class ScenarioResult:
    name: str
    cost_p10: float
    cost_p50: float
    cost_p90: float
    cost_mean: float
    prob_cheapest: float
    prob_on_time: Optional[float]
    risk_spread: float  # p90/p50 - 1，越大越险


def _scenario_judge(steps):
    from src.dual_engine.scenario_validation import judge

    return judge("validate", "", {"steps": steps})


def _num_facts(value, label, field, steps, refill):
    """Extract typed facts for one numeric field (old _num order).

    Appends one step; returns (True, float) when the field is a
    non-negative finite number, else (False, None) after appending
    the invalid step. The verdict itself is the TS core's.
    """
    try:
        not_number = isinstance(value, bool) or not isinstance(
            value, (int, float))
    except Exception as exc:  # noqa: BLE001 - 按旧序重放
        steps.append({"code": "captured_error", "field": field})
        refill.append(exc)
        return False, None
    if not_number:
        steps.append({"code": "num_not_number", "field": field})
        refill.append(f"{label}不是数值：{type(value).__name__}")
        return False, None
    try:
        number = float(value)
    except OverflowError:
        steps.append({"code": "num_overflow", "field": field})
        refill.append(f"{label}超出 float 范围")
        return False, None
    except Exception as exc:  # noqa: BLE001 - 按旧序重放
        steps.append({"code": "captured_error", "field": field})
        refill.append(exc)
        return False, None
    if not math.isfinite(number):
        try:
            message = f"{label}不是有限数：{value!r}"
        except Exception as exc:  # noqa: BLE001 - 按旧序重放
            steps.append({"code": "captured_error", "field": field})
            refill.append(exc)
            return False, None
        steps.append({"code": "num_nonfinite", "field": field})
        refill.append(message)
        return False, None
    if number < 0.0:
        steps.append({"code": "num_below_min", "field": field})
        refill.append(f"{label}不能小于 0.0：{number}")
        return False, None
    steps.append({"code": "ok", "field": field})
    refill.append(None)
    return True, number


def _option_facts(opt, steps, refill):
    """Extract one option's step facts in the old _validate order.

    Returns the cleaned ScenarioOption when every step is ok,
    else None after appending the first invalid step (extraction
    stops there, mirroring the old short-circuit).
    """
    try:
        is_option = isinstance(opt, ScenarioOption)
    except Exception as exc:  # noqa: BLE001 - 按旧序重放
        steps.append({"code": "captured_error"})
        refill.append(exc)
        return None
    if not is_option:
        steps.append({"code": "option_not_scenario"})
        refill.append(f"方案不是 ScenarioOption：{type(opt).__name__}")
        return None
    steps.append({"code": "ok"})
    refill.append(None)
    try:
        name = scenario_name_or_none(opt.name)
    except Exception as exc:  # noqa: BLE001 - 按旧序重放
        steps.append({"code": "captured_error", "field": "name"})
        refill.append(exc)
        return None
    if not name:
        steps.append({"code": "name_empty", "field": "name"})
        refill.append("方案名须为有界单行文字")
        return None
    steps.append({"code": "ok", "field": "name"})
    refill.append(None)
    try:
        defect_raw = opt.defect_rate
    except Exception as exc:  # noqa: BLE001
        steps.append({"code": "captured_error", "field": "defect_rate"})
        refill.append(exc)
        return None
    ok, defect = _num_facts(
        defect_raw, "次品率", "defect_rate", steps, refill)
    if not ok:
        return None
    if defect > 1.0:
        steps.append({"code": "defect_gt_one", "field": "defect_rate"})
        refill.append(f"次品率不能大于 1：{defect}")
        return None
    steps.append({"code": "ok", "field": "defect_rate"})
    refill.append(None)
    cleaned = {"name": name, "defect_rate": defect}
    for field, label in (
            ("quantity", "数量"), ("unit_cost", "单价"),
            ("fixed_cost", "固定费"), ("lead_days", "交期天数"),
            ("lead_std_days", "交期波动"), ("volatility", "价格波动")):
        try:
            raw = getattr(opt, field)
        except Exception as exc:  # noqa: BLE001
            steps.append({"code": "captured_error", "field": field})
            refill.append(exc)
            return None
        ok, number = _num_facts(raw, label, field, steps, refill)
        if not ok:
            return None
        if field == "quantity":
            if number <= 0:
                steps.append({
                    "code": "quantity_not_positive", "field": field})
                refill.append("数量必须为正")
                return None
            steps.append({"code": "ok", "field": field})
            refill.append(None)
        if field == "volatility" and number > MAX_VOLATILITY:
            steps.append({"code": "num_below_min",
                          "field": field})
            refill.append(
                f"价格波动不能超过 {MAX_VOLATILITY}：{number}")
            return None
        cleaned[field] = number
    return ScenarioOption(**cleaned)


def _validate_all(options, trials, seed, deadline_days):
    """Scenario validation adapter over the TS sole authority.

    Judgement lives ONLY in
    ``sidecar/src/scenario-validation-judgement.ts`` (IPC
    ``scenario.validation``, dual-engine 139A); this function
    extracts typed step facts in the old evaluation order
    (trials, seed, deadline, options shape, each option, empty,
    duplicate names), stopping extraction at the first invalid
    step exactly as the deleted Python judgement short-circuited,
    and refills cleaned options / error messages locally --
    option names and numeric values never cross IPC. Core
    unavailable fails closed: no verdict is fabricated and no
    simulation runs. Python old judgement (_num/_validate and
    the simulate header checks) is deleted.
    """
    steps = []
    refill = []

    def captured(exc, field=None):
        step = {"code": "captured_error"}
        if field:
            step["field"] = field
        steps.append(step)
        refill.append(exc)

    def judge_or_raise():
        # scenario-check 20261227: a tampered verdict never runs a
        # refused simulation; only the TS shape agreeing with the
        # step facts sent is honoured.
        from .scenario_value import validation_verdict_or_none

        verdict = validation_verdict_or_none(
            _scenario_judge(steps), steps)
        if verdict is None:
            raise ScenarioError("情景校验判定不可用（fail-closed）")
        if verdict["outcome"] == "ok":
            return
        item = refill[verdict["step"]]
        if isinstance(item, BaseException):
            raise item
        raise ScenarioError(item)

    try:
        trials_bad = bool(
            isinstance(trials, bool) or not isinstance(trials, int)
            or trials < 1 or trials > _MAX_TRIALS)
    except Exception as exc:  # noqa: BLE001
        captured(exc, "trials")
        judge_or_raise()
    if trials_bad:
        try:
            message = f"抽样次数须 1..{_MAX_TRIALS} 整数"
        except Exception as exc:  # noqa: BLE001
            captured(exc, "trials")
            judge_or_raise()
        steps.append({"code": "trials_invalid", "field": "trials"})
        refill.append(message)
        judge_or_raise()
    steps.append({"code": "ok", "field": "trials"})
    refill.append(None)
    try:
        seed_bad = bool(
            isinstance(seed, bool) or not isinstance(seed, int)
            or seed < 0 or seed > MAX_SEED)
    except Exception as exc:  # noqa: BLE001
        captured(exc, "seed")
        judge_or_raise()
    if seed_bad:
        try:
            message = "seed 须非负整数且不超 2^63-1"
        except Exception as exc:  # noqa: BLE001
            captured(exc, "seed")
            judge_or_raise()
        steps.append({"code": "seed_invalid", "field": "seed"})
        refill.append(message)
        judge_or_raise()
    steps.append({"code": "ok", "field": "seed"})
    refill.append(None)
    deadline = None
    if deadline_days is not None:
        ok, deadline = _num_facts(
            deadline_days, "交期期限", "deadline_days", steps, refill)
        if not ok:
            judge_or_raise()
    try:
        shape_bad = bool(
            options is None
            or isinstance(options, (str, bytes, dict)))
    except Exception as exc:  # noqa: BLE001
        captured(exc, "options")
        judge_or_raise()
    if shape_bad:
        steps.append({"code": "options_not_sequence", "field": "options"})
        refill.append("方案不是序列")
        judge_or_raise()
    steps.append({"code": "ok", "field": "options"})
    refill.append(None)
    opts = []
    try:
        iterator = iter(options)
    except Exception as exc:  # noqa: BLE001
        captured(exc, "options")
        judge_or_raise()
    while True:
        try:
            opt = next(iterator)
        except StopIteration:
            break
        except Exception as exc:  # noqa: BLE001
            captured(exc, "options")
            judge_or_raise()
        cleaned = _option_facts(opt, steps, refill)
        if cleaned is None:
            judge_or_raise()
        opts.append(cleaned)
        if len(opts) > MAX_SCENARIO_OPTIONS:
            steps.append({"code": "options_not_sequence",
                          "field": "options"})
            refill.append(
                f"方案数不能超过 {MAX_SCENARIO_OPTIONS}")
            judge_or_raise()
    if not opts:
        steps.append({"code": "options_empty", "field": "options"})
        refill.append("至少给一个方案")
        judge_or_raise()
    steps.append({"code": "ok", "field": "options"})
    refill.append(None)
    names = [o.name for o in opts]
    if len(set(names)) != len(names):
        steps.append({"code": "names_duplicate", "field": "options"})
        refill.append("方案名不能重复")
        judge_or_raise()
    steps.append({"code": "ok", "field": "options"})
    refill.append(None)
    judge_or_raise()
    return opts, deadline


def simulate_scenarios(
    options: Sequence[ScenarioOption],
    *,
    trials: Any = 10_000,
    seed: Any = 42,
    deadline_days: Any = None,
) -> List[ScenarioResult]:
    """多方案蒙特卡洛对比；同 seed 可复现。非法输入 fail-closed。"""
    opts, deadline = _validate_all(options, trials, seed, deadline_days)

    import numpy as np

    rng = np.random.default_rng(seed)
    costs: List[Any] = []
    leads: List[Any] = []
    for o in opts:
        if o.volatility > 0:
            v = o.volatility
            sigma = math.sqrt(
                math.log1p(v * v) if v <= 1.0 else
                2.0 * math.log(v) + math.log1p(1.0 / (v * v)))
            price = o.unit_cost * rng.lognormal(
                mean=-0.5 * sigma ** 2, sigma=sigma, size=trials)
        else:
            price = np.full(trials, o.unit_cost)
        if o.defect_rate >= 1.0:
            defect = np.ones(trials)
        elif o.defect_rate > 0:
            a = o.defect_rate * _BETA_CONCENTRATION
            b = (1.0 - o.defect_rate) * _BETA_CONCENTRATION
            defect = rng.beta(a, b, size=trials)
        else:
            defect = np.zeros(trials)
        with np.errstate(over='ignore', invalid='ignore'):
            cost = (o.quantity * price * (1.0 + defect)
                    + o.fixed_cost)
        if not np.isfinite(cost).all():
            raise ScenarioError(f"方案 {o.name} 成本超出有限范围")
        costs.append(cost)
        if o.lead_std_days > 0:
            lead = rng.normal(
                o.lead_days, o.lead_std_days, size=trials)
            if not np.isfinite(lead).all():
                raise ScenarioError(
                    f"方案 {o.name} 交期超出有限范围")
            leads.append(np.maximum(lead, 0.0))
        else:
            leads.append(np.full(trials, o.lead_days))

    stacked = np.vstack(costs)
    # Ties split the cheapest credit equally; argmin alone
    # gave the first of identical options 100% / 0%.
    is_min = stacked == np.min(stacked, axis=0)
    cheapest_credit = is_min / np.sum(is_min, axis=0)
    results: List[ScenarioResult] = []
    for i, o in enumerate(opts):
        samples = costs[i].tolist()
        p10 = percentile(samples, 10)
        p50 = percentile(samples, 50)
        p90 = percentile(samples, 90)
        results.append(ScenarioResult(
            name=o.name,
            cost_p10=round(p10, 4),
            cost_p50=round(p50, 4),
            cost_p90=round(p90, 4),
            cost_mean=round(float(np.mean(costs[i])), 4),
            prob_cheapest=round(
                float(np.mean(cheapest_credit[i])), 4),
            prob_on_time=(round(float(np.mean(leads[i] <= deadline)), 4)
                          if deadline is not None else None),
            risk_spread=round(p90 / p50 - 1.0, 4) if p50 > 0 else 0.0,
        ))
    return results


def result_to_dict(r: ScenarioResult) -> Dict[str, Any]:
    judged = scenario_result_or_none(r)
    if judged is None:
        raise ScenarioError("推演结果形状非法")
    return judged
