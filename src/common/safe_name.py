"""导出文件名安全化唯一权威在 TS 核心（双引擎 96A）。

此前 gateway.data_portability 与 portable_export.service 各写
一份同正则判定，后收敛为本模块 Python 判定；现判定（首尾
Python 空白剥离、非允许字符 run 折叠单连字符、首尾 .- 剥离、
120 码点截断、空回 fallback、Windows 保留名首段判定 +
guard 参数绑定）已真移植到 ``sidecar/src/safe-name.ts``
（IPC ``export.safe_name``），本模块只提取 typed facts
（逐码点类别、保留名符号码、guard 布尔；文件名与 fallback
不进 IPC）并按回码本地回填。核心不可用抛 RuntimeError
fail-closed，绝不本地猜文件名。distribution.coordination 的
租约名映射（哈希后缀防撞）语义不同，刻意分离。
"""
from __future__ import annotations

from typing import Any

# 逐码点类别（事实提取，非判定）：0 其他 / 1 允许 /
# 2 点 / 3 连字符 / 4 Python 空白。
_RESERVED_ALPHABET = "CONPRAUXLMT123456789"


def _facts(text: str) -> tuple[list[int], list[int]]:
    classes: list[int] = []
    symbols: list[int] = []
    for ch in text:
        if ch.isspace():
            classes.append(4)
        elif ch == ".":
            classes.append(2)
        elif ch == "-":
            classes.append(3)
        elif (
            ch == "_"
            or "0" <= ch <= "9"
            or "A" <= ch <= "Z"
            or "a" <= ch <= "z"
            or "\u4e00" <= ch <= "\u9fff"
        ):
            classes.append(1)
        else:
            classes.append(0)
        upper = ch.upper()
        symbols.append(
            _RESERVED_ALPHABET.index(upper) + 1
            if len(upper) == 1 and upper in _RESERVED_ALPHABET
            else 0
        )
    return classes, symbols


def safe_file_name(value: Any, fallback: str = "item", *,
                   guard_windows_reserved: bool = False) -> str:
    text = str(value or "")
    classes, symbols = _facts(text)
    from src.dual_engine import safe_name as _core

    try:
        verdict = _core.default_client().call(
            "sanitize",
            _core.GLOBAL_SPACE,
            {
                "classes": classes,
                "symbols": symbols,
                "guard_windows_reserved": bool(guard_windows_reserved),
            },
        )
    except Exception as exc:
        raise RuntimeError(
            f"safe name core unavailable: {exc}") from exc
    if not isinstance(verdict, dict) or "units" not in verdict:
        raise RuntimeError("safe name core unavailable: bad verdict")
    if verdict.get("use_fallback"):
        return fallback
    name = "".join(
        "-" if unit == -1 else text[unit] for unit in verdict["units"]
    )
    if verdict.get("prefix_underscore"):
        name = f"_{name}"
    return name


__all__ = ["safe_file_name"]
