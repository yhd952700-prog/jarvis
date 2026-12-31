"""生活组共享小账本机制（与 finance_ledger/health_summary 同式）。

每条记录带 space_id，跨 Space 按不存在处理；空 space fail-closed；
JSON 原子落盘。判定为确定性本地计算，零新依赖、不联网、不外发。
"""
from __future__ import annotations
from src.common.atomic_write import load_json_file

import json
import threading
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Optional

_lock = threading.Lock()


class LifeError(ValueError):
    """生活组非法操作（fail-closed）。"""


def require_space(space_id: Any) -> str:
    # Exact-type first (backend A14): evil str/int subclasses
    # crash bool/str/strip hooks; garbage reads empty, fail-closed.
    space = str(space_id).strip() if type(space_id) in (str, int) else ""
    if not space:
        raise LifeError("必须带 space_id（Space 隔离，fail-closed）")
    return space


def require_text(value: Any, field: str, limit: int = 200) -> str:
    text = str(value).strip() if type(value) in (str, int, float) else ""
    if not text:
        raise LifeError(f"{field} 不能为空")
    return text[:limit]


def parse_day(value: Any, field: str = "日期") -> date:
    if type(value) is date:
        return value
    try:
        if type(value) is not str:
            raise ValueError("not exact str")
        return date.fromisoformat(value.strip()[:10])
    except ValueError:
        raise LifeError(
            f"{field} 非法（须 ISO 日期）: {type(value).__name__}") from None


def parse_dt(value: Any, field: str = "时间") -> datetime:
    if type(value) is datetime:
        return value
    try:
        if type(value) is not str:
            raise ValueError("not exact str")
        return datetime.fromisoformat(value.strip())
    except ValueError:
        raise LifeError(
            f"{field} 非法（须 ISO 日期时间）: {type(value).__name__}") from None


def money(value: Any, field: str = "金额", *, allow_zero: bool = True) -> Decimal:
    if type(value) not in (str, int, float, Decimal):
        raise LifeError(f"{field} 非法: {type(value).__name__}")
    try:
        amount = value if type(value) is Decimal else Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise LifeError(f"{field} 非法: {type(value).__name__}") from None
    if not amount.is_finite() or abs(amount) > Decimal("1e15"):
        raise LifeError(f"{field} 非法: {type(value).__name__}")
    if amount < 0 or (amount == 0 and not allow_zero):
        raise LifeError(f"{field} 须为正数: {type(value).__name__}")
    return amount


def currency(value: Any) -> str:
    # Currency judgement (currency-sweep 2026-12-26): the
    # local isalpha() rule accepted non-ASCII alpha ("ÄBC")
    # while the locale authority requires [A-Z]{3}; one
    # judgement, locale_value.
    from src.common.locale_value import currency_code_or_none

    code = currency_code_or_none(value)
    if code is None:
        raise LifeError(f"币种非法（须三字母代码）: {value!r}")
    return code


def store_path(name: str, env_var: str,
               path: Optional[Path] = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(name, env_var=env_var))


def load(name: str, env_var: str, key: str,
         path: Optional[Path] = None) -> dict:
    try:
        raw = load_json_file(store_path(name, env_var, path))
    except Exception:
        return {key: []}
    if not isinstance(raw, dict):
        return {key: []}
    raw.setdefault(key, [])
    return raw


def save(name: str, env_var: str, state: dict,
         path: Optional[Path] = None) -> None:
    from src.common.atomic_write import atomic_write_json

    atomic_write_json(store_path(name, env_var, path), state)
