"""用户通知文案截断唯一权威在 TS 核心（双引擎 97A）。

alert_push / approval_push / goal_notify 此前各写一份逐字相同的
``_shorten``，后收敛为本模块 Python 判定；现判定（Python 空白
split 折叠单空格、len<=limit 直回、value[:limit-1].rstrip()
加省略号、负/零 limit 切片怪癖、float/str limit 旧 TypeError
序）已真移植到 ``sidecar/src/notify-shorten.ts``（IPC
``notify.shorten``），本模块只提取 typed facts（逐码点空白
类别、limit 种类与数值；通知原文不进 IPC）并按回码本地回填。
核心不可用抛 RuntimeError fail-closed，绝不本地编造文案。
"""
from __future__ import annotations

import math
from typing import Any

__all__ = ["shorten_text"]


def _limit_facts(limit: Any) -> tuple[str, str, str]:
    if isinstance(limit, bool):
        return "int", str(int(limit)), "bool"
    if isinstance(limit, int):
        return "int", str(limit), "int"
    if isinstance(limit, float):
        if math.isnan(limit):
            return "float", "nan", "float"
        if math.isinf(limit):
            return "float", "inf" if limit > 0 else "-inf", "float"
        return "float", repr(limit), "float"
    return "other", "", type(limit).__name__


def shorten_text(text: Any, limit: int) -> str:
    """折叠空白后截断到 ``limit`` 字，超长以省略号收尾。"""
    from src.common.notify_value import shorten_text_or_none

    value = shorten_text_or_none(text)
    if value is None:
        raise TypeError("notification text must be bounded text")
    classes = [1 if ch.isspace() else 0 for ch in value]
    limit_kind, limit_text, limit_type = _limit_facts(limit)
    from src.dual_engine import notify_shorten as _core

    try:
        verdict = _core.default_client().call(
            "shorten",
            _core.GLOBAL_SPACE,
            {
                "classes": classes,
                "limit_kind": limit_kind,
                "limit_text": limit_text,
                "limit_type": limit_type,
            },
        )
    except Exception as exc:
        raise RuntimeError(
            "notify shorten core unavailable: "
            f"{type(exc).__name__}") from exc
    from src.common.notify_value import shorten_units_or_none

    units = shorten_units_or_none(verdict, len(value))
    if units is None:
        raise RuntimeError("notify shorten core unavailable: bad verdict")
    error = verdict.get("error")
    if error == "limit_compare":
        raise TypeError(
            "'<=' not supported between instances of "
            f"'int' and '{limit_type}'")
    if error == "slice_type":
        raise TypeError(
            "slice indices must be integers or None or have "
            "an __index__ method")
    out = "".join(
        " " if unit == -1 else value[unit] for unit in units
    )
    if verdict.get("ellipsis") is True:
        out += "…"
    return out
