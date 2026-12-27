"""集成框架层判定唯一权威（integration-check 20261226）。

registry / approval_gate / base_adapter 的名字、旗标、审批
凭单、config 与 status 形状同走本模块；各适配器本体判定归
各自权威，不重判。假值字符串（"false"）永不读成功/已连接/
健康，容器形状永不 str() 化 repr 身份骑行、永不 unhashable
崩面。
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Optional

_MAX_NAME = 128
_MAX_TOKEN = 256
_MAX_DETAIL = 500


def _clean_text(value: Any, limit: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf")
           for ch in text):
        return None
    return text


def adapter_name_or_none(value: Any) -> Optional[str]:
    """适配器名：单行有界文字，垃圾读 None 不崩不骑行。"""
    return _clean_text(value, _MAX_NAME)


def adapter_name(value: Any) -> str:
    name = adapter_name_or_none(value)
    if name is None:
        raise ValueError("invalid adapter name")
    return name


def approval_token_or_none(value: Any) -> Optional[str]:
    """operation / approval_id 凭单：无空白单行有界文字。"""
    text = _clean_text(value, _MAX_TOKEN)
    if text is None or any(ch.isspace() for ch in text):
        return None
    return text


def true_flag(value: Any) -> bool:
    """开关/成功结论只认真 True，假值字符串绝不开闸。"""
    return value is True


def config_text(value: Any, what: str, limit: int = 2048,
                required: bool = False) -> Optional[str]:
    """config 文字字段：None 读 None（必填拒绝），容器拒绝。"""
    if value is None:
        if required:
            raise ValueError(f"invalid integration config {what}")
        return None
    if not isinstance(value, str):
        raise ValueError(f"invalid integration config {what}")
    text = value.strip()
    if required and not text:
        raise ValueError(f"invalid integration config {what}")
    if len(text) > limit or any(
            unicodedata.category(ch) in ("Cc", "Cs")
            for ch in text):
        raise ValueError(f"invalid integration config {what}")
    return text or None


def config_int_or_default(value: Any, default: int,
                          low: int, high: int) -> int:
    """timeout/max_retries：真整数钳带宽，垃圾回默认不崩。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    if not low <= value <= high:
        return default
    return value


def status_count(value: Any) -> int:
    """status 计数清洗：真整数非负封顶，垃圾读 0。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(0, min(value, 10 ** 12))


def status_seconds(value: Any) -> float:
    """status 时长/时刻清洗：有限非负数，垃圾读 0.0。"""
    if isinstance(value, bool) or not isinstance(
            value, (int, float)):
        return 0.0
    num = float(value)
    if not math.isfinite(num) or num < 0:
        return 0.0
    return min(num, 10 ** 12)


def status_moment_or_none(value: Any) -> Optional[float]:
    num = status_seconds(value)
    return num if num > 0 else None


def detail_text(value: Any) -> str:
    """审计/错误详情进留痕前脱敏有界单行。"""
    text = value if isinstance(value, str) else ""
    from src.common.redaction import redact_text
    cleaned = " ".join(redact_text(text).split())
    return cleaned[:_MAX_DETAIL]


def probe_value_ok(value: Any) -> bool:
    """探活键值：None/False/"false"/空串不读健康。

    空 list/dict 保留（hubspot results、medium data 空结果
    仍是真应答）；其余真值读健康。
    """
    if value is None or value is False:
        return False
    if isinstance(value, str):
        return value.strip().lower() not in ("", "false", "0", "no")
    return True


def metadata_copy(value: Any) -> dict:
    """注册表 metadata / status extra 出参拷贝：JSON 安全有界，
    凭据键掩码，调用方事后改嵌套不毒化存量。"""
    if not isinstance(value, dict):
        return {}
    from src.common.enterprise_value import ent_plain
    cleaned = ent_plain(value)
    return cleaned if isinstance(cleaned, dict) else {}
