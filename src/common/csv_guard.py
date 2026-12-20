"""CSV 公式注入防护唯一权威。

以 ``= + - @ \t \r`` 开头的文本在 Excel/Sheets 里会被当公式执行，
导出时前缀单引号中和。此前 gateway.data_portability 与
portable_export.service 各写一份逐字相同的 ``_csv_cell``。
"""

from __future__ import annotations

from typing import Any


def csv_safe_cell(value: Any) -> Any:
    """防 CSV 公式注入：危险前缀文本加单引号，其余原样返回。"""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value
