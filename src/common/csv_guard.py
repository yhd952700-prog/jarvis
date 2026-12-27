"""CSV 公式注入防护唯一权威在 TS 核心（双引擎 202A）。

此前 gateway.data_portability 与 portable_export.service
各写一份逐字相同的 ``_csv_cell``，收敛为本模块 Python
判定（``= + - @ \\t \\r`` 开头文本前缀单引号中和，其余
原样返回）；现判定已真移植到
``sidecar/src/csv-guard-judgement.ts``（IPC ``csv.guard``），
本模块只按旧序提取 typed facts（isinstance 种类、
``value[:1]`` 切片探针的底层首字码点或 null、探针错误
源）并按回码本地拼引号/原样返回。单元格原文绝不进
IPC。核心不可用抛错 fail-closed，绝不本地编造判定、
绝不以编造的 passthrough 放行未防护单元格。
"""

from __future__ import annotations

from typing import Any

__all__ = ["csv_safe_cell"]


def csv_safe_cell(value: Any) -> Any:
    """防 CSV 公式注入：危险前缀文本加单引号，其余原样返回。

    判定在 TS 核心（dual202 A），本函数只提取探针事实：
    isinstance 种类在先，字符串才跑旧的 ``value[:1]``
    切片探针；探针异常由核心选源后本地原样重抛。拼引号
    留在本地，str 子类拼接行为不变。
    """
    from src.common.csv_value import csv_verdict_or_none
    from src.dual_engine.csv_guard_judgement import (
        CsvGuardContractError,
        judge,
    )

    errors: dict[str, BaseException] = {}
    if isinstance(value, str):
        facts: dict[str, Any] = {"value_kind": "str"}
        try:
            head = value[:1]
        except Exception as exc:  # probe failure: core selects
            errors["head_probe"] = exc
            facts["error_source"] = "head_probe"
        else:
            # Underlying leading code point only; a
            # str-subclass head is read through the
            # base storage so no extra probe runs, and
            # a non-str head (evil slice) has no code
            # point, matching the old tuple-membership
            # miss for non-text heads.
            if isinstance(head, str):
                plain = str.__getitem__(head, slice(None))
                facts["head_code"] = \
                    ord(plain) if len(plain) == 1 else None
            else:
                facts["head_code"] = None
    else:
        facts = {"value_kind": "other"}
    verdict = csv_verdict_or_none(
        judge("csv_guard_judgement", facts), facts)
    if verdict is None:
        # csv-check 续批 b: tampered verdict (unknown action,
        # extra secret keys) passed dangerous cells through.
        raise CsvGuardContractError(
            "csv guard core refused: malformed verdict")
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "prefix_quote":
        return "'" + value
    return value
