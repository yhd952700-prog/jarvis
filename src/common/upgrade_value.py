"""升级形状判定唯一权威（upgrade-check 20261226）。

download/version 已覆盖下载与版本一致性；本模块管升级模型直构、
自动更新签名门、查版间隔与通知结果形状。假值串绝不真值读
（``"false"`` 不是已验证/已通知/离线），容器绝不 repr 骑行，
坏形状读 None/False 由调用方按各自错误口径拒绝。sha256/size
判定委托 download_value，不另立副本。
"""
from __future__ import annotations

import math
from typing import Any, Optional

from src.common.download_value import judged_release_size, judged_sha256, judged_signature
from src.common.sanitize_value import judged_text

CHANNELS = ("stable", "testing")
_INTERVAL_MIN = 60.0
_INTERVAL_CAP = 366 * 24 * 3600.0
_DELAY_CAP = 366 * 24 * 3600.0
_COUNT_CAP = 10**9


def judged_flag(value: Any) -> bool:
    """只有真 True 为真；"false"/1/容器一律 False（fail-closed）。"""
    return value is True


def judged_count(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 0 or value > _COUNT_CAP:
        return None
    return value


def judged_required_text(value: Any) -> Optional[str]:
    text = judged_text(value)
    if text is None or not text.strip():
        return None
    return text


def judged_optional_text(value: Any) -> Any:
    """None 原样；文本原样；其余读 False 哨兵。"""
    if value is None:
        return None
    text = judged_text(value)
    return text if text is not None else False


def judged_channel(value: Any) -> Optional[str]:
    text = judged_text(value)
    if text is None:
        return None
    text = text.strip()
    return text if text in CHANNELS else None


def judged_interval(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    if isinstance(value, str):
        try:
            value = float(value.strip())
        except ValueError:
            return None
    if not isinstance(value, (int, float)):
        return None
    out = float(value)
    if not math.isfinite(out) or out < _INTERVAL_MIN or out > _INTERVAL_CAP:
        return None
    return out


def judged_delay(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    out = float(value)
    if not math.isfinite(out) or out < 0 or out > _DELAY_CAP:
        return None
    return out


def judged_path_tuple(value: Any) -> Optional[tuple]:
    """裸串不是路径表（逐字拆是缺陷）；须 tuple/list 且全为非空文本。"""
    if not isinstance(value, (tuple, list)):
        return None
    out = []
    for item in value:
        text = judged_required_text(item)
        if text is None:
            return None
        out.append(text)
    return tuple(out)


def clean_notify_row(row: Any) -> dict:
    """通知结果清洗：ok 只有真 True，channel/detail 只认文本。"""
    if isinstance(row, dict):
        ok, channel, detail = row.get("ok"), row.get("channel"), row.get("detail")
    elif row is None or isinstance(row, (str, bytes, list, tuple, int, float, bool)):
        return {"channel": "unknown", "ok": False, "detail": ""}
    else:
        ok = getattr(row, "ok", False)
        channel = getattr(row, "channel", "unknown")
        detail = getattr(row, "detail", "")
    channel_text = judged_text(channel)
    detail_text = judged_text(detail)
    return {
        "channel": channel_text.strip() if channel_text and channel_text.strip() else "unknown",
        "ok": judged_flag(ok),
        "detail": detail_text if detail_text is not None else "",
    }


__all__ = [
    "CHANNELS", "clean_notify_row", "judged_channel", "judged_count",
    "judged_delay", "judged_flag", "judged_interval",
    "judged_optional_text", "judged_path_tuple", "judged_release_size",
    "judged_required_text", "judged_sha256", "judged_signature",
]
