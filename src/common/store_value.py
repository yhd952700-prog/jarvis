"""Intel store 形状判定唯一权威（store-check 20261227）。

osi_* 记录写面判定与读面清洗、许可证/建议 verdict 回填判定同走
本模块：exact 类型（子类钩子不跑）、有界、旗标只认真 bool、
secret 键不骑行。存量坏行读面清洗，不回写不删。
"""
from __future__ import annotations

import json
import math
import unicodedata
from typing import Any, Optional
from src.common.policy_value import CONTROL_FORMAT_SURROGATE_CATEGORIES

_TEXT_MAX = 4096
_LONG_MAX = 100_000
_LIST_MAX = 256
_LIMIT_MAX = 10_000


def _bad_chars(text: str) -> bool:
    for ch in text:
        cat = unicodedata.category(ch)
        if cat in CONTROL_FORMAT_SURROGATE_CATEGORIES:
            return True
    return False


def exact_text(value: Any, *, max_len: int = _TEXT_MAX,
               allow_empty: bool = False) -> str:
    if type(value) is not str or type(max_len) is not int \
            or len(value) > max_len \
            or (allow_empty is not True and not value.strip()) \
            or _bad_chars(value):
        raise ValueError("intel store text shape is invalid")
    return value


def opt_text(value: Any, *, max_len: int = _TEXT_MAX) -> Optional[str]:
    if value is None:
        return None
    return exact_text(value, max_len=max_len, allow_empty=True)


def long_text(value: Any) -> str:
    if type(value) is not str or len(value) > _LONG_MAX:
        raise ValueError("intel store text shape is invalid")
    return value


def opt_long_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    return long_text(value)


def flag_int(value: Any) -> int:
    """写面旗标：只认真 bool，假值串绝不读真。"""
    if value is True:
        return 1
    if value is False:
        return 0
    raise ValueError("intel store flag shape is invalid")


def stock_flag(value: Any) -> int:
    """读面清洗：只有真 1/True 算真，存量 'false' 文本读 0。"""
    return 1 if value is True or (type(value) is int and value == 1) else 0


def judged_bool(value: Any) -> bool:
    if value is True or value is False:
        return value
    raise ValueError("intel verdict flag shape is invalid")


def stars_or_none(value: Any) -> Optional[int]:
    if value is None:
        return None
    if type(value) is not int or value < 0 or value > 100_000_000:
        raise ValueError("intel store stars shape is invalid")
    return value


def text_list_json(value: Any) -> str:
    if type(value) is not list or len(value) > _LIST_MAX:
        raise ValueError("intel store list shape is invalid")
    items = [exact_text(item, max_len=512) for item in value]
    return json.dumps(items, ensure_ascii=False)


def _clean_detail(value: Any, depth: int = 0) -> Any:
    from src.common.redaction import _is_secret_key

    if depth > 6:
        raise ValueError("intel store details shape is invalid")
    if value is None or value is True or value is False:
        return value
    if type(value) is int:
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("intel store details shape is invalid")
        return value
    if type(value) is str:
        return long_text(value)
    if type(value) is list:
        if len(value) > _LIST_MAX:
            raise ValueError("intel store details shape is invalid")
        return [_clean_detail(item, depth + 1) for item in value]
    if type(value) is dict:
        if len(value) > _LIST_MAX:
            raise ValueError("intel store details shape is invalid")
        out = {}
        for key, item in value.items():
            if type(key) is not str or len(key) > 512 or _bad_chars(key):
                raise ValueError("intel store details shape is invalid")
            if _is_secret_key(key):
                continue
            out[key] = _clean_detail(item, depth + 1)
        return out
    raise ValueError("intel store details shape is invalid")


def details_json(value: Any) -> str:
    if type(value) is not list:
        raise ValueError("intel store details shape is invalid")
    return json.dumps(_clean_detail(value), ensure_ascii=False)


def dict_json(value: Any) -> str:
    if type(value) is not dict:
        raise ValueError("intel store details shape is invalid")
    return json.dumps(_clean_detail(value), ensure_ascii=False)


def judged_limit(value: Any) -> Optional[int]:
    if value is None:
        return None
    if type(value) is not int or value < 1 or value > _LIMIT_MAX:
        raise ValueError("intel store limit shape is invalid")
    return value


def db_path_or_raise(value: Any) -> str:
    if type(value) is str and value == ":memory:":
        return value
    return exact_text(value, max_len=4096)


def repo_url_or_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    return exact_text(value, max_len=2048)


def judged_indices(value: Any, count: int) -> list[int]:
    if type(value) is not list or len(value) > count:
        raise ValueError("intel verdict indices shape is invalid")
    seen: set[int] = set()
    for index in value:
        if type(index) is not int or index < 0 or index >= count \
                or index in seen:
            raise ValueError("intel verdict indices shape is invalid")
        seen.add(index)
    return list(value)


def clean_row(row: dict[str, Any]) -> dict[str, Any]:
    """读面清洗：旗标列只认真 1，其余原样（存量不回写不删）。"""
    out = dict(row) if type(row) is dict else {}
    for key in ("allowed", "requires_note", "adoptable"):
        if key in out:
            out[key] = stock_flag(out[key])
    return out
