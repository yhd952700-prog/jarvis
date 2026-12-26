"""批量判定唯一权威（bulk-check 20261226）。

Salesforce Bulk Job 写/读面、告警 bulk-add 容器、Bulkhead 配置/
注册表形状同走本模块。batch_result（批汇总/工具批量/任务批量）
既有权威不重判。
"""
from __future__ import annotations

import json
import math
import unicodedata
from typing import Any, Optional

_OPERATIONS = {"insert", "update", "upsert", "delete", "hardDelete"}
_CONTENT_TYPES = {"JSON", "CSV"}
_CLOSE_STATES = {"UploadComplete", "Aborted"}
_JOB_STATES = {"Open", "UploadComplete", "InProgress", "JobComplete",
               "Failed", "Aborted"}
TERMINAL_JOB_STATES = {"JobComplete", "Failed", "Aborted"}
_MAX_RECORDS = 10000
_MAX_RULES = 1000


def _token(value: Any, limit: int = 128) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs") for ch in text):
        return None
    return text


def _require_token(value: Any, what: str, limit: int = 128) -> str:
    text = _token(value, limit)
    if text is None:
        raise ValueError(f"invalid {what}")
    return text


def bulk_job_payload(object_type, operation, external_id_field=None,
                     content_type="JSON") -> dict:
    """create_bulk_job 写面判定；upsert 必须带外部 id 字段。"""
    obj = _require_token(object_type, "bulk object_type")
    if operation not in _OPERATIONS:
        raise ValueError("invalid bulk operation")
    if content_type not in _CONTENT_TYPES:
        raise ValueError("invalid bulk content_type")
    payload = {"object": obj, "operation": operation,
               "contentType": content_type}
    if external_id_field is not None:
        payload["externalIdFieldName"] = _require_token(
            external_id_field, "bulk external_id_field")
    elif operation == "upsert":
        raise ValueError("upsert requires external_id_field")
    return payload


def bulk_job_id_or_raise(value) -> str:
    return _require_token(value, "bulk job_id")


def bulk_close_state_or_raise(value) -> str:
    if value not in _CLOSE_STATES:
        raise ValueError("invalid bulk close state")
    return value


def bulk_records_or_raise(records) -> list:
    """记录集：非空有界 dict 列表，逐项须 JSON 可序列化。"""
    if not isinstance(records, (list, tuple)) or not records:
        raise ValueError("bulk records must be a non-empty list")
    if len(records) > _MAX_RECORDS:
        raise ValueError("bulk records exceed limit")
    out = []
    for rec in records:
        if not isinstance(rec, dict):
            raise ValueError("bulk record must be a dict")
        try:
            json.dumps(rec)
        except (TypeError, ValueError) as exc:
            raise ValueError("bulk record not JSON serializable") from exc
        out.append(rec)
    return out


def bulk_wait_or_raise(wait_for_completion, max_wait_seconds):
    """wait 只认真 bool；等待上限有限带宽。"""
    if not isinstance(wait_for_completion, bool):
        raise ValueError("wait_for_completion must be bool")
    if isinstance(max_wait_seconds, bool) or not isinstance(
            max_wait_seconds, (int, float)):
        raise ValueError("invalid max_wait_seconds")
    wait = float(max_wait_seconds)
    if not math.isfinite(wait) or wait < 0 or wait > 86400:
        raise ValueError("invalid max_wait_seconds")
    return wait_for_completion, wait


def _count(value) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value if 0 <= value <= 10 ** 12 else 0


def bulk_job_fields(data) -> dict:
    """Bulk Job 读面清洗：坏形状读空/0，extra 副本不别名。"""
    if not isinstance(data, dict):
        data = {}
    state = data.get("state")
    return {
        "id": _token(data.get("id")) or "",
        "object_type": _token(data.get("object")) or "",
        "operation": data.get("operation")
        if data.get("operation") in _OPERATIONS else "",
        "state": state if state in _JOB_STATES else "",
        "created_date": _token(data.get("createdDate"), 64) or "",
        "system_modstamp": _token(data.get("systemModstamp"), 64) or "",
        "number_records_processed": _count(data.get("numberRecordsProcessed")),
        "number_records_failed": _count(data.get("numberRecordsFailed")),
        "number_records_successful": _count(
            data.get("numberRecordsSuccessful")),
        "extra": dict(data),
    }


def bulkhead_config_or_raise(max_concurrent, max_queue_size,
                             queue_timeout, name):
    """Bulkhead 配置：真整数带宽、超时有限、名字单行。"""
    if isinstance(max_concurrent, bool) or not isinstance(
            max_concurrent, int) or not 1 <= max_concurrent <= 100000:
        raise ValueError("invalid max_concurrent")
    if isinstance(max_queue_size, bool) or not isinstance(
            max_queue_size, int) or not (
            max_queue_size == -1 or 0 <= max_queue_size <= 100000):
        raise ValueError("invalid max_queue_size")
    timeout = bulkhead_timeout_or_raise(queue_timeout)
    return (max_concurrent, max_queue_size, timeout,
            _require_token(name, "bulkhead name"))


def bulkhead_timeout_or_raise(value):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("invalid bulkhead timeout")
    timeout = float(value)
    if not math.isfinite(timeout) or timeout < 0 or timeout > 86400:
        raise ValueError("invalid bulkhead timeout")
    return timeout


def bulkhead_name_or_none(value) -> Optional[str]:
    return _token(value)


def rules_container_or_raise(rules) -> list:
    """bulk-add 容器：裸串/字典/None 拒绝，有界列表。"""
    if not isinstance(rules, (list, tuple)):
        raise ValueError("rules must be a list")
    if len(rules) > _MAX_RULES:
        raise ValueError("rules exceed limit")
    return list(rules)
