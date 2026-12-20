"""成功率判定唯一权威（TS 双引擎核心判定）。

为什么需要这一层：学习/进化判定此前是裸比较（observed > baseline），
小样本噪声即可判「改进」——3 次成功 2 次就宣称优于 50% 基线，纯属
自欺。V3 学习进化的地基是先有可信判定：给定成功/试验计数，用
Beta 后验（均匀先验 Beta(1,1)）算后验均值、95% 可信区间与
P(真实率 > 基线)，样本不足如实判 insufficient，绝不冒充改进。

判定唯一权威现为 TS 核心 ``sidecar/src/rate-judgement.ts``
（双引擎第二十七批 A 真移植，判定形态 Paperclip MIT
validators）：计数/基线校验与拒绝文案、确定性网格后验积分、
improved/regressed/inconclusive/insufficient 四态判定全在核心。
本模块只做事实提取与适配：成功/试验计数与基线编码为 typed
facts 进 IPC（只送计数与基线数值，不送任何内容），Python
判定（含旧网格积分）已删。本模块是全仓成功率/批准率判定的
唯一出口；进化基准守卫与学习成效展示都只认这里，禁止再手写
裸比较或 Wilson 公式第二实现。

fail-closed：计数非法（负数、成功>试验、bool、非整数、基线越界）
一律抛 ValueError（核心拒绝文案逐字保留），巨整数超 float 范围
抛 OverflowError；核心不可用抛 RuntimeError，不回落手写公式、
不编造判定。
"""

from __future__ import annotations

import math
from typing import Any

__all__ = ["judge_rate", "MIN_TRIALS"]

#: 少于此试验数一律 insufficient（后验太宽，判定无意义）。
#: 判定阈值本身在 TS 核心；此处只保留既有常量出口供调用方展示。
MIN_TRIALS = 10

_SAFE_INT = 2**53 - 1


def _value_fact(value: Any) -> dict[str, Any]:
    """事实提取（非判定）：单值编码，只送类型/数值，不送内容。"""
    if isinstance(value, bool):
        return {"t": "bool"}
    if isinstance(value, int):
        if abs(value) <= _SAFE_INT:
            return {"t": "int", "v": value}
        return {"t": "bigint", "text": str(value)}
    if isinstance(value, float):
        if math.isfinite(value):
            return {"t": "number", "v": value}
        return {"t": "nonfinite"}
    return {"t": "other", "type": type(value).__name__}


def judge_rate(successes: Any, trials: Any, baseline: Any = 0.5) -> dict[str, Any]:
    """Beta 后验判定：successes/trials 是否可信地优于 baseline 率。

    返回 dict：rate（原始率，trials=0 时 None）、posterior_mean、
    ci_low/ci_high（95% 可信区间）、prob_above_baseline、
    verdict ∈ {improved, regressed, inconclusive, insufficient}。
    判定唯一权威是 TS 核心 ``sidecar/src/rate-judgement.ts``；
    本函数只提取事实与适配结果。非法输入一律 ValueError，
    巨整数 OverflowError，核心不可用 RuntimeError（fail-closed），
    绝不编造判定。
    """
    from src.dual_engine.rate_judgement import (
        GLOBAL_SPACE,
        RateJudgementRefusalError,
        default_client,
    )

    params = {
        "successes": _value_fact(successes),
        "trials": _value_fact(trials),
        "baseline": _value_fact(baseline),
    }
    try:
        result = default_client().call("judge", GLOBAL_SPACE, params)
    except RateJudgementRefusalError as exc:
        if exc.reason == "rate_invalid":
            raise ValueError(str(exc)) from exc
        if exc.reason == "rate_overflow":
            raise OverflowError(str(exc)) from exc
        raise
    except Exception as exc:  # 核心不可用 fail-closed，不回落手写公式
        raise RuntimeError(
            f"rate judgement core unavailable: {exc}") from exc
    return {
        # 计数原样回显（核心已校验；巨整数不经 float 往返丢精度）。
        "successes": successes,
        "trials": trials,
        "baseline": float(result["baseline"]),
        "rate": result["rate"],
        "posterior_mean": float(result["posterior_mean"]),
        "ci_low": float(result["ci_low"]),
        "ci_high": float(result["ci_high"]),
        "prob_above_baseline": float(result["prob_above_baseline"]),
        "verdict": result["verdict"],
    }
