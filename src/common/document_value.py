"""文档形状判定唯一权威（document-check 20261226）。

文档生成/管理面收容器/裸串/非有限数时绝不 str() repr 骑行、
绝不逐字拆、绝不把 NaN/inf 静默写成空单元格假成功、非法
XML 字符绝不崩成 500（判 ValueError，网关回 400 人话）。
管理读面垃圾行/敏感键绝不骑行，deleted="false" 绝不读已删。
限额判定仍归 TS document-limits 核心，本模块只判形状；
通用文本/计数/敏感键清洗委托 sanitize/knowledge/upgrade。
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, Optional

from src.common.knowledge_value import clean_metadata
from src.common.sanitize_value import judged_text
from src.common.upgrade_value import judged_count

__all__ = [
    "clean_document_chunk",
    "clean_document_row",
    "judged_document_cell",
    "judged_document_count",
    "judged_document_id",
    "judged_document_sequence",
    "judged_document_text",
    "judged_document_title",
    "document_error_parts",
    "document_verdict_or_none",
    "judged_document_method",
    "judged_document_params",
    "judged_document_refusal_params",
    "judged_document_space",
]

# XML 1.0 非法字符（openpyxl/pptx/pdf 共同底线）。
_ILLEGAL_XML = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x84\x86-\x9f\ud800-\udfff\ufffe\uffff]"
)
_SENSITIVE = {
    "token", "approval_id", "password", "secret", "api_key", "apikey",
    "authorization", "credential", "credentials", "private_key",
    "access_token", "refresh_token",
}


def _check_chars(text: str) -> str:
    if _ILLEGAL_XML.search(text):
        raise ValueError("文档内容含非法控制字符。")
    return text


def judged_document_title(value: Any) -> str:
    """标题/表名：str 原样 strip；None 读空（限额核心判空）；
    int 数字标题转文本；容器/bool/float 判坏，绝不 repr。"""
    text = judged_text(value, allow_int=True)
    if text is None:
        raise TypeError("文档标题必须是文本。")
    return _check_chars(text).strip()


def judged_document_text(value: Any) -> str:
    """段落/要点/单元格文本：None 读空，str 原样，有限数字
    转文本；容器/bool/非有限数判坏，绝不 repr/假空。"""
    if value is None:
        return ""
    if isinstance(value, bool):
        raise TypeError("文档文本必须是文本。")
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("文档数字必须是有限数。")
        return str(value)
    text = judged_text(value)
    if text is None:
        raise TypeError("文档文本必须是文本。")
    return _check_chars(text)


def judged_document_sequence(value: Any, what: str) -> list:
    """序列只认 list/tuple；None 读空；裸串绝不逐字拆。"""
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        raise TypeError(f"{what}必须是列表。")
    return list(value)


def judged_document_cell(value: Any) -> Any:
    """XLSX 单元格：空/布尔/有限数字/文本原样（= 开头公式
    保留）；容器/非有限数/非法字符判坏，绝不 repr/静默空。"""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("单元格数字必须是有限数。")
        return value
    text = judged_text(value)
    if text is None:
        raise TypeError("单元格必须是文本或数字。")
    return _check_chars(text)


def judged_document_id(value: Any) -> Optional[str]:
    """文档 id 只认非空文本；容器/垃圾读 None，绝不 repr 匹配。"""
    text = judged_text(value)
    if text is None:
        return None
    text = text.strip()
    return text or None


def judged_document_count(value: Any, default: int = 0) -> int:
    count = judged_count(value)
    return default if count is None else count


def _clean_value(value: Any, depth: int = 0) -> Any:
    if depth > 6:
        return None
    if isinstance(value, dict):
        return {
            str(k): _clean_value(v, depth + 1)
            for k, v in value.items()
            if isinstance(k, str) and k.strip().lower() not in _SENSITIVE
        }
    if isinstance(value, (list, tuple)):
        return [_clean_value(v, depth + 1) for v in value[:100]]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return None


def clean_document_row(value: Any) -> Optional[Dict[str, Any]]:
    """文档列表行清洗：非 dict/无合法 id 的行丢弃，敏感键
    剥离，chunks/page_count 计数判定，文本字段容器读空。"""
    if not isinstance(value, dict):
        return None
    doc_id = judged_document_id(value.get("document_id"))
    if doc_id is None:
        return None
    row = _clean_value(value)
    row["document_id"] = doc_id
    for key in ("source", "title", "owner", "filename", "file_type",
                "content_hash", "space_id", "owner_account_id"):
        if key in row and not isinstance(row[key], str):
            row[key] = None
    if "chunks" in row:
        row["chunks"] = judged_document_count(row["chunks"])
    if "page_count" in row and row["page_count"] is not None:
        row["page_count"] = judged_document_count(row["page_count"]) or None
    if isinstance(row.get("metadata"), dict):
        try:
            row["metadata"] = clean_metadata(row["metadata"])
        except ValueError:
            row["metadata"] = {}
    return row


def clean_document_chunk(value: Any) -> Optional[Dict[str, Any]]:
    """文档块清洗：非 dict 丢弃，敏感键剥离，heading_path
    裸串是一个标题绝不逐字拆，容器文本读空。"""
    if not isinstance(value, dict):
        return None
    chunk = _clean_value(value)
    heading = value.get("heading_path")
    if isinstance(heading, str):
        chunk["heading_path"] = [heading] if heading.strip() else []
    elif isinstance(heading, (list, tuple)):
        chunk["heading_path"] = [h for h in heading if isinstance(h, str)]
    else:
        chunk["heading_path"] = []
    for key in ("text", "context_header", "owner_account_id", "space_id"):
        if key in chunk and not isinstance(chunk[key], str):
            chunk[key] = ""
    if isinstance(chunk.get("metadata"), dict):
        try:
            chunk["metadata"] = clean_metadata(chunk["metadata"])
        except ValueError:
            chunk["metadata"] = {}
    return chunk


# --- document-limits adapter judgement (pdf-check 20261227) ---
# Envelope/method/params/error delegate failure_value; verdict and
# refusal params only accept the TS core's real shapes.

def judged_document_space(value):
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_document_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_document_params(value):
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def document_error_parts(error):
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "document limits core refused"
    parts["params"] = judged_document_refusal_params(parts["params"])
    return parts


def judged_document_refusal_params(value):
    """Only typed refusal params; garbage/secret keys dropped."""
    if type(value) is not dict:
        return {}
    out = {}
    for key in ("sheet", "row", "index"):
        v = value.get(key)
        if type(v) is int and 0 <= v <= 100000:
            out[key] = v
    stage = value.get("stage")
    if type(stage) is str and re.fullmatch(r"[a-z_]{1,32}", stage):
        out["stage"] = stage
    if type(value.get("use_default")) is bool:
        out["use_default"] = value["use_default"]
    return out


def document_verdict_or_none(method, verdict, expected_plans=None):
    """Only the TS document-limits core's real verdict shape."""
    if type(verdict) is not dict or verdict.get("ok") is not True:
        return None
    if method == "xlsx_sheets":
        if set(verdict) != {"ok", "name_plans"}:
            return None
        plans = verdict["name_plans"]
        if type(plans) is not list or len(plans) > 20:
            return None
        if expected_plans is not None and len(plans) != expected_plans:
            return None
        for plan in plans:
            if type(plan) is not dict or set(plan) != {
                    "use_default", "final_code"}:
                return None
            if type(plan["use_default"]) is not bool:
                return None
            if type(plan["final_code"]) is not int \
                    or not 0 <= plan["final_code"] <= 100000:
                return None
        return {"ok": True, "name_plans": [dict(p) for p in plans]}
    if set(verdict) != {"ok"}:
        return None
    return {"ok": True}
