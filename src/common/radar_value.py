"""雷达残留形状判定唯一权威（radar-check 2026-12-27）。

探针实证：ingest 容器 space/kind/label/file_path 经
``str()`` 把 repr（含 secret）入账；裸串 values 逐字拆成
假序列、bool/NaN/Inf 样本入账；容器 store path 崩
TypeError；指纹容器路径/垃圾 hasher 崩、容器返回值原样
存账本；TS outcome 篡改（verdict 串/bool/99、plan 垃圾、
非 dict）崩或编造 risk/watch 发现。

本模块只判形状，语义判定仍归 TS 核心（radar-ingest /
radar-assessment）：垃圾在进 IPC/账本前 fail-closed，
绝不回吐容器 repr。文本判定委托 signal_value。
"""
from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any, Optional

from src.common.signal_value import bounded_text

__all__ = [
    "ingest_shape_error", "judged_fingerprint", "judged_pairs",
    "judged_radar_method", "judged_radar_params",
    "judged_radar_space", "judged_store_path", "outcome_code",
    "radar_error_parts", "save_shape_error",
]


def _is_text(raw: Any, max_len: int = 4096) -> bool:
    # Whitespace-only is semantic emptiness for the TS core to
    # judge with its field-specific message, not shape garbage.
    return bounded_text(raw, max_len) is not None or (
        isinstance(raw, str) and not raw.strip())


def ingest_shape_error(
    *, space_id: Any, kind: Any, label: Any, values: Any,
    intervals: Any, file_path: Any, favorable: Any,
) -> Optional[str]:
    """ingest 入参形状：垃圾返回中性错误文案，合法返回 None。

    只判形状（真文本/真序列/有限真数/区间行真文本），
    空值与语义合法性仍由 TS 核心裁定。
    """
    for raw in (space_id, kind, label, favorable):
        if raw is not None and not isinstance(raw, str):
            return "雷达信号字段形状非法"
        if isinstance(raw, str) and raw and not _is_text(raw):
            return "雷达信号字段形状非法"
    if file_path is not None and not isinstance(file_path, str):
        return "雷达信号字段形状非法"
    if isinstance(file_path, str) and file_path \
            and not _is_text(file_path):
        return "雷达信号字段形状非法"
    if values is not None:
        if not isinstance(values, (list, tuple)):
            return "雷达序列形状非法"
        for item in values:
            if isinstance(item, bool) \
                    or not isinstance(item, (int, float)) \
                    or not math.isfinite(float(item)):
                return "雷达序列样本非法"
    if intervals is not None:
        if not isinstance(intervals, (list, tuple)):
            return "雷达日程区间形状非法"
        for row in intervals:
            if not isinstance(row, dict):
                continue  # 非 dict 行语义归 TS 核心裁定
            for key in ("start", "end", "label"):
                raw = row.get(key)
                if raw is not None and not isinstance(raw, str):
                    return "雷达日程区间形状非法"
    return None


def judged_store_path(raw: Any) -> Optional[Path]:
    """账本路径：真文本/PathLike 有界无控制字符，否则 None。"""
    if isinstance(raw, os.PathLike):
        raw = os.fspath(raw)
    text = bounded_text(raw, 1024)
    return Path(text) if text else None


def save_shape_error(state: Any) -> Optional[str]:
    """落账状态形状：dict 且 findings 真列表，否则中性错误。"""
    if not isinstance(state, dict):
        return "雷达账本状态形状非法"
    findings = state.get("findings")
    if findings is not None and not isinstance(findings, list):
        return "雷达账本状态形状非法"
    signals = state.get("signals")
    if signals is not None and not isinstance(signals, list):
        return "雷达账本状态形状非法"
    return None


def judged_fingerprint(raw: Any) -> Optional[str]:
    """指纹返回值：有界真文本才算指纹，容器/垃圾读 None。"""
    return bounded_text(raw, 256)


def outcome_code(outcome: Any, key: str, valid: range) -> Optional[int]:
    """TS outcome 编码：真 int（非 bool）且在合法域内，否则 None。"""
    if not isinstance(outcome, dict):
        return None
    raw = outcome.get(key)
    if isinstance(raw, bool) or not isinstance(raw, int):
        return None
    return raw if raw in valid else None


# ── radar-check-b 20261227: dual contract + scan residual ──
# Residual faces: radar-ingest / radar-assessment contract
# envelope/build/unwrap/transport/sidecar echoed container
# reprs (secrets included), crashed on unhashable method /
# bare params / non-mapping response or sidecar outcome;
# schedule pairs unbounded duplicates. Judgement delegates
# to failure_value; no second copy.

def judged_radar_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_radar_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_radar_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def radar_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = fallback
    return parts


def judged_pairs(outcome: Any, rows_len: int,
                 cap: int = 200) -> list:
    """TS schedule pairs: judged index pairs, deduped, capped."""
    pairs = outcome.get("pairs") if isinstance(outcome, dict) else []
    if not isinstance(pairs, (list, tuple)):
        return []
    seen: set = set()
    out: list = []
    for pair in pairs:
        if not (isinstance(pair, (list, tuple)) and len(pair) == 2
                and all(isinstance(i, int) and not isinstance(i, bool)
                        and 0 <= i < rows_len for i in pair)):
            continue
        key = (pair[0], pair[1])
        if key in seen:
            continue
        seen.add(key)
        out.append(key)
        if len(out) >= cap:
            break
    return out
