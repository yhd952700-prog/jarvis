"""导出文件名安全化唯一权威（backend-five17 分片 B）。

此前 gateway.data_portability 与 portable_export.service 各写
一份同正则判定；前者另有 Windows 保留名守卫，经参数绑定，
后者不加（既有导出名不改）。distribution.coordination 的
租约名映射（哈希后缀防撞）语义不同，刻意分离。
"""
from __future__ import annotations

import re
from typing import Any

_SAFE_NAME = re.compile(r"[^0-9A-Za-z_\u4e00-\u9fff.-]+")
_WINDOWS_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{index}" for index in range(1, 10)),
    *(f"LPT{index}" for index in range(1, 10)),
}


def safe_file_name(value: Any, fallback: str = "item", *,
                   guard_windows_reserved: bool = False) -> str:
    name = _SAFE_NAME.sub("-", str(value or "").strip()).strip(".-")
    name = name[:120] or fallback
    if guard_windows_reserved and name.split(".")[0].upper() in _WINDOWS_RESERVED:
        name = f"_{name}"
    return name


__all__ = ["safe_file_name"]
