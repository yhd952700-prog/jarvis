"""字节大小格式化唯一权威单出口（委托 rich 单位选取）。

全球扩展第二十五批分片 B 真替换：此前五处手写 1024 单位循环同一
职责——``src.artifacts.cli._fmt_bytes``、
``src.backup.backup_manager`` 的 ``size_human``/``total_size_human``、
``src.cli.status_commands._fmt_bytes``、
``src.desktop.diagnostics.format_bytes``。探针实测旧缺陷：NaN/inf
五面照单全收印 ``nan GB``/``inf TB``；负数四面四样（诊断钳 0、
其余印负大小）；bool 当 1 B；超大值封顶不一致（诊断封 GB 印
``1048576.0 GB``、artifacts/status 封 TB、backup 封 PB）；诊断面
字符串输入直接 ``TypeError`` 崩溃。

现单位选取委托 rich（MIT，锁 15.0.0，已直接声明、used:yes；
第二十二批 B 文本表格面之后 filesize 面扩面）的
``rich.filesize.pick_unit_and_suffix``（base=1024）为唯一权威，
本模块只做产品契约外壳，不再手写单位循环：

- 版式保既有三套契约：``integer_bytes`` B 整数 + 其余小数
  （artifacts/diagnostics）；``decimals=2``（backup）；
  ``binary_units`` KiB/MiB 拼写（status）。单位统一进位至 EB/EiB，
  不再各面封顶。
- fail-closed：bool/非数值/NaN/inf/负数/非法小数位一律
  :class:`ByteFormatError`，绝不印 ``nan``/负大小或猜测；调用面
  各自回既有兜底文案（``-``/``未知``/``0 B``）。
- rich 延迟导入保冷启动；缺失直接 ``ImportError``，绝不回落手写
  单位循环（回落即第二权威）。
"""

from __future__ import annotations

import math
from typing import Any

__all__ = ["ByteFormatError", "format_byte_size"]

_DECIMAL_UNITS = ["B", "KB", "MB", "GB", "TB", "PB", "EB"]
_BINARY_UNITS = ["B", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB"]
_BASE = 1024


class ByteFormatError(ValueError):
    """字节大小契约非法（fail-closed）。"""


def format_byte_size(
    value: Any,
    *,
    decimals: int = 1,
    binary_units: bool = False,
    integer_bytes: bool = False,
) -> str:
    """把有限非负字节数格式化为人类可读大小（1024 进位）。

    ``decimals`` 为非 B 单位（及非 ``integer_bytes`` 时的 B）的
    小数位；坏输入抛 :class:`ByteFormatError`。
    """
    if (
        isinstance(decimals, bool)
        or not isinstance(decimals, int)
        or not 0 <= decimals <= 6
    ):
        raise ByteFormatError(f"decimals 非法：{decimals!r}")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ByteFormatError(f"字节数须为数值：{value!r}")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ByteFormatError(f"字节数须为有限非负数：{value!r}")

    from rich.filesize import pick_unit_and_suffix

    units = _BINARY_UNITS if binary_units else _DECIMAL_UNITS
    divisor, unit = pick_unit_and_suffix(int(number), units, _BASE)
    places = 0 if (integer_bytes and unit == "B") else decimals
    return f"{number / divisor:.{places}f} {unit}"
