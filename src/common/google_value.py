"""Google Workspace/Sheets 面判定唯一权威（google-check 20261226）。

Gmail/Calendar/Sheets 写面形状与读面解析同走本模块；token 判定
委托 gdrive_value 既有权威，id 判定委托 crm_value，不重判。
垃圾写形状抛 ValueError 零调用拒绝；读面垃圾清洗/跳过坏行，
绝不崩整表、绝不 repr 身份骑行、裸串绝不逐字拆。
"""
from __future__ import annotations

import unicodedata
from typing import Any, Dict, List, Optional

from src.common.crm_value import crm_id_or_raise
from src.common.gdrive_value import gd_token_value

__all__ = [
    "gw_calendar_id_or_raise", "gw_count_value", "gw_event_out",
    "gw_id_or_raise", "gw_keywords", "gw_max_results_or_raise",
    "gw_message_out", "gw_message_rows", "gw_query_or_raise",
    "gw_range_or_raise", "gw_sheet_values", "gw_sheet_write_out",
    "gw_text_or_raise", "gw_text_value", "gw_time_or_raise",
    "gw_token_value", "gw_values_or_raise",
]

_MAX_COUNT = 10 ** 12


def _clean(value: Any, limit: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(unicodedata.category(ch) in ("Cc", "Cs") for ch in text):
        return None
    return text


def gw_token_value(value: Any) -> Optional[str]:
    return gd_token_value(value)


def gw_text_value(value: Any, limit: int = 10000) -> str:
    """读面文字：真字符串清洗，垃圾读空（不 repr）。"""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if len(text) > limit or any(
            unicodedata.category(ch) in ("Cc", "Cs") for ch in text):
        return text[:limit] if len(text) > limit else ""
    return text


def gw_text_or_raise(value: Any, what: str, limit: int = 10000,
                     allow_empty: bool = False) -> str:
    if allow_empty and (value is None or value == ""):
        return ""
    text = _clean(value, limit)
    if text is None:
        raise ValueError(f"invalid google {what}")
    return text


def gw_query_or_raise(value: Any) -> str:
    if value is None or value == "":
        return ""
    return gw_text_or_raise(value, "query", 500)


def gw_max_results_or_raise(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("invalid google max_results")
    return max(1, min(value, 50))


def gw_id_or_raise(value: Any, what: str = "id") -> str:
    # 路径段 id：斜杠由调用方 quote 转义（既有口径），只拒
    # 容器/空白/控制字；纯数字 id 委托 crm 判定。
    if isinstance(value, int) and not isinstance(value, bool):
        return crm_id_or_raise(value, what)
    text = _clean(value, 320)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError(f"invalid google {what}")
    return text


def gw_calendar_id_or_raise(value: Any) -> str:
    # 日历 id 可为邮箱形；拒容器/空白/控制字，斜杠由 quote 转义。
    text = _clean(value, 320)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError("invalid google calendar_id")
    return text


def gw_time_or_raise(value: Any, what: str) -> str:
    if value is None or value == "":
        return ""
    return gw_text_or_raise(value, what, 64)


def gw_message_rows(data: Any) -> List[Dict[str, Any]]:
    rows = data.get("messages") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return []
    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        out.append({k: v for k, v in row.items()
                    if isinstance(k, str) and _clean(v, 320) is not None})
    return out


def gw_message_out(data: Any, fallback_id: str) -> Dict[str, Any]:
    if not isinstance(data, dict):
        data = {}
    payload = data.get("payload")
    raw = payload.get("headers") if isinstance(payload, dict) else None
    headers = {}
    if isinstance(raw, list):
        for h in raw:
            if isinstance(h, dict):
                name = gw_text_value(h.get("name"), 128).lower()
                if name:
                    headers[name] = gw_text_value(h.get("value"), 2000)
    return {
        "id": gw_text_value(data.get("id"), 320) or fallback_id,
        "from": headers.get("from", ""),
        "subject": headers.get("subject", ""),
        "date": headers.get("date", ""),
        "snippet": gw_text_value(data.get("snippet"), 2000),
    }


def gw_keywords(value: Any) -> List[str]:
    """规则关键词：裸串是一个，list 逐项清洗，垃圾读空。"""
    if isinstance(value, str):
        text = _clean(value, 200)
        return [text] if text else []
    if isinstance(value, list):
        return [t for t in (_clean(v, 200) for v in value) if t]
    return []


def _when(data: Dict[str, Any], key: str) -> str:
    node = data.get(key)
    if not isinstance(node, dict):
        return ""
    return gw_text_value(node.get("dateTime"), 64) or \
        gw_text_value(node.get("date"), 64)


def gw_event_out(data: Any) -> Dict[str, Any]:
    if not isinstance(data, dict):
        data = {}
    meet_url = ""
    conf = data.get("conferenceData")
    points = conf.get("entryPoints") if isinstance(conf, dict) else None
    if isinstance(points, list):
        for point in points:
            if isinstance(point, dict) and \
                    gw_text_value(point.get("entryPointType"), 64) == "video":
                meet_url = gw_text_value(point.get("uri"), 500)
                break
    return {
        "id": gw_text_value(data.get("id"), 320),
        "title": gw_text_value(data.get("summary"), 1000),
        "start": _when(data, "start"),
        "end": _when(data, "end"),
        "location": gw_text_value(data.get("location"), 1000),
        "description": gw_text_value(data.get("description"), 10000),
        "meet_url": meet_url,
        "html_link": gw_text_value(data.get("htmlLink"), 1000),
    }


def gw_range_or_raise(value: Any) -> str:
    return gw_text_or_raise(value, "range", 500)


def _cell_value(value: Any) -> Optional[str]:
    if isinstance(value, str):
        return value[:10000]
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return str(value) if abs(value) <= _MAX_COUNT else None
    if isinstance(value, float) and value == value and \
            abs(value) != float("inf"):
        return repr(value)
    return None


def gw_sheet_values(data: Any) -> List[List[str]]:
    values = data.get("values") if isinstance(data, dict) else None
    if not isinstance(values, list):
        return []
    out = []
    for row in values:
        if not isinstance(row, list):
            continue
        out.append([_cell_value(c) or "" for c in row])
    return out


def gw_values_or_raise(values: Any) -> List[List[Any]]:
    if not isinstance(values, (list, tuple)) or not values:
        raise ValueError("invalid sheets values")
    out = []
    for row in values:
        if not isinstance(row, (list, tuple)):
            raise ValueError("invalid sheets values row")
        clean_row = []
        for cell in row:
            if _cell_value(cell) is None and cell != "":
                raise ValueError("invalid sheets cell")
            clean_row.append(cell)
        out.append(clean_row)
    return out


def gw_count_value(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value if 0 <= value <= _MAX_COUNT else 0
    if isinstance(value, str) and value.strip().isdigit():
        parsed = int(value.strip())
        return parsed if parsed <= _MAX_COUNT else 0
    return 0


def gw_sheet_write_out(data: Any, fallback_id: str) -> Dict[str, Any]:
    if not isinstance(data, dict):
        data = {}
    updates = data.get("updates")
    if not isinstance(updates, dict):
        updates = {}
    return {
        "spreadsheet_id": gw_text_value(data.get("spreadsheetId"), 320)
        or fallback_id,
        "updated_range": gw_text_value(
            updates.get("updatedRange") or data.get("updatedRange"), 500),
        "updated_rows": gw_count_value(
            updates.get("updatedRows", data.get("updatedRows"))),
        "updated_cells": gw_count_value(
            updates.get("updatedCells", data.get("updatedCells"))),
    }
