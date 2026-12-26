"""规则面形状判定唯一权威（rule-check 20261226）。

只判形状：文本必须是真字符串、有界、单行/多行控制字符门。
规则是否命中/生效仍归各 TS 判定核心，本模块不建第二判定。
"""

from __future__ import annotations
import math
import unicodedata


def _bad_char(ch: str, multiline: bool) -> bool:
    if ch in "\n\t" and multiline:
        return False
    if unicodedata.category(ch) in ("Cc", "Cs", "Cf"):
        return ch not in ("\u200c", "\u200d")
    return False


def rule_text_or_none(value, *, max_len: int, multiline: bool = False):
    if not isinstance(value, str) or len(value) > max_len:
        return None
    if any(_bad_char(ch, multiline) for ch in value):
        return None
    return value


def rule_label_or_none(value, *, max_len: int = 200):
    text = rule_text_or_none(value, max_len=max_len)
    return text.strip() if text is not None else None


def stored_text_or_empty(value, *, max_len: int, multiline: bool = False) -> str:
    text = rule_text_or_none(value, max_len=max_len, multiline=multiline)
    return text if text is not None else ""


def finite_epoch_or_none(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) and value >= 0 else None


def single_line_for_block(value: str) -> str:
    return " ".join(str(value).split())
