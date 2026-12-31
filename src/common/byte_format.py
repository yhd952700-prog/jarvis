"""字节大小格式化唯一权威在 TS 核心（双引擎 201A）。

此前五处手写 1024 单位循环收敛为本模块 Python 判定（rich
``pick_unit_and_suffix`` 单位选取 + 产品契约外壳：decimals 门、
有限非负数值门、既有小数位/单位拼写版式、坏输入
fail-closed）；现判定已真移植到
``sidecar/src/byte-format-judgement.ts``（IPC ``byte.format``），
本模块只按旧序分阶段提取 typed facts（isinstance 种类、
float() 探针结果的精确十进制串、binary/integer 真值探针；
失败门绝不探后续操作数）并按回码本地回填错误文案。核心
不可用抛错 fail-closed，绝不本地编造大小文案，rich 不再
在此路径导入。调用面各自回既有兜底文案
（``-``/``未知``/``0 B``）的契约不变。
"""

from __future__ import annotations

from typing import Any

__all__ = ["ByteFormatError", "format_byte_size"]


class ByteFormatError(ValueError):
    """字节大小契约非法（fail-closed）。"""


def _judge(phase: str, facts: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    """One staged judgement call; a probe exception the
    core selects is re-raised locally in the old order."""
    from src.dual_engine.byte_format_judgement import judge

    verdict = judge("byte_format_judgement", {"phase": phase, **facts})
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    return verdict


def format_byte_size(
    value: Any,
    *,
    decimals: int = 1,
    binary_units: bool = False,
    integer_bytes: bool = False,
) -> str:
    """把有限非负字节数格式化为人类可读大小（1024 进位）。

    ``decimals`` 为非 B 单位（及非 ``integer_bytes`` 时的 B）的
    小数位；坏输入抛 :class:`ByteFormatError`。判定在 TS 核心
    （dual201 A），本函数只提取探针事实。
    """
    # decimals gate first (old order): kind + exact int
    # text only; int.__repr__ bypasses subclass probes
    # the old comparison never ran.
    if isinstance(decimals, bool):
        decimals_facts: dict[str, Any] = {"decimals_kind": "bool"}
    elif isinstance(decimals, int):
        decimals_facts = {
            "decimals_kind": "int",
            "decimals_text": int.__repr__(decimals),
        }
    else:
        decimals_facts = {"decimals_kind": "other"}
    verdict = _judge("decimals_gate", decimals_facts, {})
    if verdict.get("action") == "error":
        raise ByteFormatError(f"decimals 非法："
                              f"{decimals if type(decimals) is int and abs(decimals) < 10**18 else type(decimals).__name__}")
    places = verdict["decimals"]

    # value gate: isinstance kind, then the float()
    # probe (evil __float__/huge-int OverflowError
    # re-raised verbatim via the core's selection).
    errors: dict[str, BaseException] = {}
    if isinstance(value, bool):
        value_facts: dict[str, Any] = {"value_kind": "bool"}
    elif isinstance(value, (int, float)):
        value_facts = {"value_kind": "number"}
        try:
            number = float(value)
        except Exception as exc:  # probe failure: core selects
            errors["float_probe"] = exc
            value_facts["error_source"] = "float_probe"
        else:
            value_facts["number_text"] = repr(number)
    else:
        value_facts = {"value_kind": "other"}
    verdict = _judge("value_gate", value_facts, errors)
    if verdict.get("action") == "error":
        if verdict.get("error_key") == "value_type":
            raise ByteFormatError(f"字节数须为数值：{type(value).__name__}")
        raise ByteFormatError(f"字节数须为有限非负数："
                              f"{value if type(value) is float or (type(value) is int and abs(value) < 10**18) else type(value).__name__}")

    # unit gate: binary truthiness probed before the
    # unit pick (old order); the integer truthiness
    # probe runs only after the pick succeeds.
    errors = {}
    unit_facts: dict[str, Any] = {
        "number_text": value_facts["number_text"],
    }
    try:
        unit_facts["binary_truthy"] = bool(binary_units)
    except Exception as exc:  # probe failure: core selects
        errors["binary_probe"] = exc
        unit_facts["error_source"] = "binary_probe"
    verdict = _judge("unit_gate", unit_facts, errors)
    if verdict.get("action") == "error":
        raise IndexError("list index out of range")

    errors = {}
    render_facts: dict[str, Any] = {
        "number_text": value_facts["number_text"],
        "decimals": places,
        "binary_truthy": unit_facts["binary_truthy"],
    }
    try:
        render_facts["integer_truthy"] = bool(integer_bytes)
    except Exception as exc:  # probe failure: core selects
        errors["integer_probe"] = exc
        render_facts["error_source"] = "integer_probe"
    verdict = _judge("render_gate", render_facts, errors)
    if verdict.get("action") == "error":
        raise IndexError("list index out of range")
    if verdict.get("places_form") == "decimals":
        # Old f-string format-spec probe of the decimals
        # operand, in its old position after rendering
        # selection; the verdict text is already fixed.
        format(decimals, "")
    return verdict["text"]
