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
from src.common.atomic_value import strict_json_loads
from src.common.redaction import contains_secret
from src.common.policy_value import CONTROL_FORMAT_SURROGATE_CATEGORIES
from src.common.policy_value import FORMAT_SURROGATE_CATEGORIES

__all__ = [
    "gw_calendar_id_or_raise", "gw_count_value", "gw_event_out",
    "gw_id_or_raise", "gw_keywords", "gw_max_results_or_raise",
    "gw_message_out", "gw_message_rows", "gw_query_or_raise",
    "gw_range_or_raise", "gw_sheet_values", "gw_sheet_write_out",
    "gw_response_json", "gw_text_or_raise", "gw_text_value",
    "gw_time_or_raise",
    "gw_token_value", "gw_values_or_raise",
]

_MAX_COUNT = 10 ** 12


def _bad(text: str) -> bool:
    return any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
               for ch in text) or contains_secret(text)


def _clean(value: Any, limit: int) -> Optional[str]:
    # gmail-check: exact str only (subclass strip/eq hooks never
    # run), bidi/format chars and secret shapes never ride.
    if type(limit) is not int:
        return None
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > limit or _bad(text):
        return None
    return text


def gw_token_value(value: Any) -> Optional[str]:
    return gd_token_value(value)


def gw_text_value(value: Any, limit: int = 10000) -> str:
    """读面文字：真字符串清洗，垃圾读空（不 repr）。"""
    if type(limit) is not int:
        return ""
    if type(value) is not str:
        return ""
    text = value.strip()[:limit]
    return "" if _bad(text) else text


def gw_text_or_raise(value: Any, what: str, limit: int = 10000,
                     allow_empty: bool = False) -> str:
    if allow_empty is True and (value is None
                                or (type(value) is str and value == "")):
        return ""
    text = _clean(value, limit)
    if text is None:
        raise ValueError(f"invalid google {what}")
    return text


def gw_query_or_raise(value: Any) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return gw_text_or_raise(value, "query", 500)


def gw_max_results_or_raise(value: Any) -> int:
    if type(value) is not int:
        raise ValueError("invalid google max_results")
    return max(1, min(value, 50))


def gw_id_or_raise(value: Any, what: str = "id") -> str:
    # 路径段 id：斜杠由调用方 quote 转义（既有口径），只拒
    # 容器/空白/控制字；纯数字 id 委托 crm 判定。
    if type(value) is int:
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
    if value is None or (type(value) is str and value == ""):
        return ""
    return gw_text_or_raise(value, what, 64)


def gw_message_rows(data: Any) -> List[Dict[str, Any]]:
    rows = dict.get(data, "messages") if type(data) is dict else None
    if type(rows) is not list:
        return []
    out = []
    for row in rows[:50]:
        if type(row) is not dict:
            continue
        clean = {k: _clean(dict.get(row, k), 320)
                 for k in ("id", "threadId")}
        out.append({k: v for k, v in clean.items() if v})
    return out


def gw_message_out(data: Any, fallback_id: str) -> Dict[str, Any]:
    if type(data) is not dict:
        data = {}
    payload = dict.get(data, "payload")
    raw = dict.get(payload, "headers") if type(payload) is dict else None
    headers: Dict[str, str] = {}
    seen = set()
    if type(raw) is list:
        for h in raw[:100]:
            if type(h) is not dict:
                continue
            name = gw_text_value(dict.get(h, "name"), 128).lower()
            if not name:
                continue
            if name in seen:
                headers[name] = ""  # duplicate header: ambiguous, drop
                continue
            seen.add(name)
            headers[name] = gw_text_value(dict.get(h, "value"), 2000)
    return {
        "id": gw_text_value(dict.get(data, "id"), 320) or fallback_id,
        "from": headers.get("from", ""),
        "subject": headers.get("subject", ""),
        "date": headers.get("date", ""),
        "snippet": gw_text_value(dict.get(data, "snippet"), 2000),
    }


def gw_keywords(value: Any) -> List[str]:
    """规则关键词：裸串是一个，list 逐项清洗，垃圾读空。"""
    if type(value) is str:
        text = _clean(value, 200)
        return [text] if text else []
    if type(value) in (list, tuple):
        return [t for t in (_clean(v, 200) for v in list(value)[:100]) if t]
    return []


def _when(data: Dict[str, Any], key: str) -> str:
    node = dict.get(data, key)
    if type(node) is not dict:
        return ""
    return gw_text_value(dict.get(node, "dateTime"), 64) or \
        gw_text_value(dict.get(node, "date"), 64)


def gw_event_out(data: Any) -> Dict[str, Any]:
    if type(data) is not dict:
        data = {}
    meet_url = ""
    conf = dict.get(data, "conferenceData")
    points = dict.get(conf, "entryPoints") if type(conf) is dict else None
    if type(points) is list:
        for point in points[:20]:
            if type(point) is dict and \
                    gw_text_value(dict.get(point, "entryPointType"), 64) == "video":
                uri = gw_text_value(dict.get(point, "uri"), 500)
                if uri.startswith("https://meet.google.com/"):
                    meet_url = uri
                break
    html_link = gw_text_value(dict.get(data, "htmlLink"), 1000)
    if not html_link.startswith("https://"):
        html_link = ""
    return {
        "id": gw_text_value(dict.get(data, "id"), 320),
        "title": gw_text_value(dict.get(data, "summary"), 1000),
        "start": _when(data, "start"),
        "end": _when(data, "end"),
        "location": gw_text_value(dict.get(data, "location"), 1000),
        "description": gw_text_value(dict.get(data, "description"), 10000),
        "meet_url": meet_url,
        "html_link": html_link,
    }


def gw_range_or_raise(value: Any) -> str:
    return gw_text_or_raise(value, "range", 500)


def _cell_value(value: Any) -> Optional[str]:
    if type(value) is str:
        # google-check-b: secret-shaped / bidi-format cells never
        # ride the read projection nor the write surface; plain
        # newlines/tabs in a cell stay legitimate.
        if len(value) > 10000 or contains_secret(value) or any(
                unicodedata.category(ch) in FORMAT_SURROGATE_CATEGORIES
                or (unicodedata.category(ch) == "Cc"
                    and ch not in "\n\t\r")
                for ch in value):
            return None
        return value
    if type(value) is int:
        return str(value) if abs(value) <= _MAX_COUNT else None
    if type(value) is float and value == value and \
            abs(value) != float("inf"):
        return repr(value)
    return None


def gw_sheet_values(data: Any) -> List[List[str]]:
    values = dict.get(data, "values") if type(data) is dict else None
    if type(values) is not list:
        return []
    out = []
    cells = 0
    for row in values[:10000]:
        if type(row) is not list:
            continue
        clean = [_cell_value(c) or "" for c in row[:256]]
        cells += len(clean)
        if cells > 100000:
            break
        out.append(clean)
    return out


def gw_values_or_raise(values: Any) -> List[List[Any]]:
    if type(values) not in (list, tuple) or not values \
            or len(values) > 1000:
        raise ValueError("invalid sheets values")
    out = []
    cells = 0
    for row in list(values):
        if type(row) not in (list, tuple) or len(row) > 256:
            raise ValueError("invalid sheets values row")
        cells += len(row)
        if cells > 100000:
            raise ValueError("invalid sheets values")
        clean_row = []
        for cell in list(row):
            if _cell_value(cell) is None and not (
                    type(cell) is str and cell == ""):
                raise ValueError("invalid sheets cell")
            clean_row.append(cell)
        out.append(clean_row)
    return out


def gw_count_value(value: Any) -> int:
    if type(value) is int:
        return value if 0 <= value <= _MAX_COUNT else 0
    if type(value) is str and len(value) <= 32 \
            and value.strip().isascii() and value.strip().isdigit():
        parsed = int(value.strip())
        return parsed if parsed <= _MAX_COUNT else 0
    return 0


def gw_sheet_write_out(data: Any, fallback_id: str) -> Dict[str, Any]:
    if type(data) is not dict:
        data = {}
    updates = dict.get(data, "updates")
    if type(updates) is not dict:
        updates = {}
    return {
        "spreadsheet_id": gw_text_value(
            dict.get(data, "spreadsheetId"), 320) or fallback_id,
        "updated_range": gw_text_value(
            dict.get(updates, "updatedRange")
            or dict.get(data, "updatedRange"), 500),
        "updated_rows": gw_count_value(
            dict.get(updates, "updatedRows",
                     dict.get(data, "updatedRows"))),
        "updated_cells": gw_count_value(
            dict.get(updates, "updatedCells",
                     dict.get(data, "updatedCells"))),
    }


def gw_response_json(resp: Any) -> Dict[str, Any]:
    """Upstream JSON body, strict: duplicate keys / NaN rejected.

    Real httpx responses carry exact bytes in ``content``; parse
    those strictly (bounded) so a duplicated ``values``/``id`` key
    cannot swap the payload last-wins.  Fakes without content fall
    back to ``json()``; garbage reads ``{}`` either way.
    """
    content = getattr(resp, "content", None)
    if type(content) is bytes:
        if len(content) > 5 * 1024 * 1024:
            return {}
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            return {}
        ok, data = strict_json_loads(text)
        return data if ok and type(data) is dict else {}
    try:
        data = resp.json()
    except Exception:
        return {}
    return data if type(data) is dict else {}
