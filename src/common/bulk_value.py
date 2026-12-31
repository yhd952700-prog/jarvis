"""批量判定唯一权威（bulk-check 20261226，续批 b 20261228）。

Salesforce Bulk Job 写/读面、告警 bulk-add 容器、Bulkhead 配置/
注册表形状同走本模块。batch_result（批汇总/工具批量/任务批量）
既有权威不重判。

续批 b 残留形状：身份第二拼写（命名空间/ADS/编码/设备名/
PUA/secret/拆分 secret/行首组合标记）委托 grant 身份权威，
舱壁名大小写/全角折叠为一身份（两池并存即隔离失效）；
evil int/str 子类钩子、巨 int float() 崩、-0.0 非规范；
记录 NaN/inf 非 JSON、巨文本/深嵌无界、evil 容器；
Job 读面 evil dict get 崩、extra 别名+secret 骑行、计数
自相矛盾造假、垃圾日期骑行；指标篡改字段崩 acquire。
"""
from __future__ import annotations

import math
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

from .auth_value import _sensitive_key
from .grant_value import _split_secret, grant_id_or_none
from .redaction import contains_secret
from src.common.policy_value import bounded_count_or_zero

_OPERATIONS = {"insert", "update", "upsert", "delete", "hardDelete"}
_CONTENT_TYPES = {"JSON", "CSV"}
_CLOSE_STATES = {"UploadComplete", "Aborted"}
_JOB_STATES = {"Open", "UploadComplete", "InProgress", "JobComplete",
               "Failed", "Aborted"}
TERMINAL_JOB_STATES = {"JobComplete", "Failed", "Aborted"}
_MAX_RECORDS = 10000
_MAX_RULES = 1000
_MAX_RECORD_TEXT = 1_000_000
_MAX_RECORD_TOTAL_TEXT = 10_000_000
_MAX_RECORD_NODES = 200_000
_MAX_RECORD_DEPTH = 32
_MAX_EXTRA_TEXT = 8192
_MAX_EXTRA_NODES = 4096


def _token(value: Any, limit: int = 128) -> Optional[str]:
    """身份判定委托 grant 权威：第二拼写绝不与裸名并存。"""
    if type(limit) is not int:
        return None
    judged = grant_id_or_none(value)
    if judged is None or len(judged) > limit:
        return None
    if judged[0] in ".-" or judged[-1] in ".-" or ".." in judged:
        return None
    return judged


def _require_token(value: Any, what: str, limit: int = 128) -> str:
    text = _token(value, limit)
    if text is None:
        raise ValueError(f"invalid {what}")
    return text


def _enum(value: Any, allowed: set) -> Optional[str]:
    """枚举只认 exact str：evil 子类相等钩子绝不骑行。"""
    if type(value) is not str:
        return None
    return value if value in allowed else None


def bulk_job_payload(object_type, operation, external_id_field=None,
                     content_type="JSON") -> dict:
    """create_bulk_job 写面判定；upsert 必须带外部 id 字段。"""
    obj = _require_token(object_type, "bulk object_type")
    operation = _enum(operation, _OPERATIONS)
    if operation is None:
        raise ValueError("invalid bulk operation")
    content_type = _enum(content_type, _CONTENT_TYPES)
    if content_type is None:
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
    state = _enum(value, _CLOSE_STATES)
    if state is None:
        raise ValueError("invalid bulk close state")
    return state


def _judged_record_value(value: Any, budget: list, depth: int) -> Any:
    """记录值判定副本：有限数、有界文本/节点/深度、exact 容器。

    NaN/inf 曾照进 NDJSON（非 JSON），巨文本/深嵌无界烧内存，
    evil dict/list 子类钩子骑行。判定后副本与调用方别名断开。
    """
    budget[0] += 1
    if budget[0] > _MAX_RECORD_NODES or depth > _MAX_RECORD_DEPTH:
        raise ValueError("bulk record exceeds bounds")
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        if not -(10 ** 19) < value < 10 ** 19:
            raise ValueError("bulk record number out of range")
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("bulk record number must be finite")
        return 0.0 if value == 0 else value
    if type(value) is str:
        if len(value) > _MAX_RECORD_TEXT:
            raise ValueError("bulk record text exceeds limit")
        budget[1] += len(value)
        if budget[1] > _MAX_RECORD_TOTAL_TEXT:
            raise ValueError("bulk records exceed total text limit")
        if any(ord(ch) < 32 and ch not in "\n\t\r" or ord(ch) == 127
               for ch in value):
            raise ValueError("bulk record text has control characters")
        return value
    if type(value) is dict:
        out = {}
        for key, item in value.items():
            if type(key) is not str or not key or len(key) > 256:
                raise ValueError("bulk record key must be bounded text")
            out[key] = _judged_record_value(item, budget, depth + 1)
        return out
    if type(value) in (list, tuple):
        return [_judged_record_value(item, budget, depth + 1)
                for item in value]
    raise ValueError("bulk record value not JSON shaped")


def bulk_records_or_raise(records) -> list:
    """记录集：非空有界 exact dict 列表，逐项判定副本。"""
    if type(records) not in (list, tuple) or not records:
        raise ValueError("bulk records must be a non-empty list")
    if len(records) > _MAX_RECORDS:
        raise ValueError("bulk records exceed limit")
    budget = [0, 0]
    out = []
    for rec in records:
        if type(rec) is not dict:
            raise ValueError("bulk record must be a dict")
        out.append(_judged_record_value(rec, budget, 0))
    return out


def _bounded_seconds(value: Any, what: str) -> float:
    """exact 数字先范围判定后转换：巨 int 绝不 float() 崩。"""
    if type(value) is int:
        if not 0 <= value <= 86400:
            raise ValueError(f"invalid {what}")
        return float(value)
    if type(value) is float:
        if not math.isfinite(value) or value < 0 or value > 86400:
            raise ValueError(f"invalid {what}")
        return 0.0 if value == 0 else value
    raise ValueError(f"invalid {what}")


def bulk_wait_or_raise(wait_for_completion, max_wait_seconds):
    """wait 只认真 bool；等待上限有限带宽。"""
    if type(wait_for_completion) is not bool:
        raise ValueError("wait_for_completion must be bool")
    return wait_for_completion, _bounded_seconds(
        max_wait_seconds, "max_wait_seconds")


_count = bounded_count_or_zero


def _date_or_empty(value: Any) -> str:
    """Job 日期读面：只认规范 ISO 且不远未来，垃圾读空。"""
    if type(value) is not str or not value or len(value) > 64:
        return ""
    text = value.strip()
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        day = parsed.date()
    except ValueError:
        try:
            day = date.fromisoformat(text)
        except ValueError:
            return ""
    today = datetime.now(timezone.utc).date()
    if day < date(1970, 1, 1) or day > today + timedelta(days=7):
        return ""
    return text


def _clean_extra(value: Any, budget: list, depth: int = 0) -> Any:
    """extra 判定副本：敏感键/secret 值剥离，有界不别名。"""
    budget[0] += 1
    if budget[0] > _MAX_EXTRA_NODES or depth > 16:
        return None
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if -(10 ** 19) < value < 10 ** 19 else None
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is str:
        if len(value) > _MAX_EXTRA_TEXT:
            return None
        if contains_secret(value) or _split_secret(value):
            return None
        return value
    if type(value) is dict:
        out = {}
        for key, item in value.items():
            if type(key) is not str or len(key) > 256 \
                    or _sensitive_key(key):
                continue
            cleaned = _clean_extra(item, budget, depth + 1)
            if cleaned is not None or item is None:
                out[key] = cleaned
        return out
    if type(value) in (list, tuple):
        return [_clean_extra(item, budget, depth + 1)
                for item in value[:1024]]
    return None


def bulk_job_fields(data) -> dict:
    """Bulk Job 读面清洗：坏形状读空/0，extra 判定副本不别名。

    evil dict get 钩子曾崩读面；计数 failed+successful 超过
    processed 是造假信封，三数同读 0 fail-closed。
    """
    if type(data) is not dict:
        data = {}
    processed = _count(data.get("numberRecordsProcessed"))
    failed = _count(data.get("numberRecordsFailed"))
    successful = _count(data.get("numberRecordsSuccessful"))
    if failed + successful > processed:
        processed = failed = successful = 0
    return {
        "id": _token(data.get("id")) or "",
        "object_type": _token(data.get("object")) or "",
        "operation": _enum(data.get("operation"), _OPERATIONS) or "",
        "state": _enum(data.get("state"), _JOB_STATES) or "",
        "created_date": _date_or_empty(data.get("createdDate")),
        "system_modstamp": _date_or_empty(data.get("systemModstamp")),
        "number_records_processed": processed,
        "number_records_failed": failed,
        "number_records_successful": successful,
        "extra": _clean_extra(data, [0]) or {},
    }


def bulkhead_config_or_raise(max_concurrent, max_queue_size,
                             queue_timeout, name):
    """Bulkhead 配置：exact 整数带宽、超时有限、名字一身份。"""
    if type(max_concurrent) is not int \
            or not 1 <= max_concurrent <= 100000:
        raise ValueError("invalid max_concurrent")
    if type(max_queue_size) is not int or not (
            max_queue_size == -1 or 0 <= max_queue_size <= 100000):
        raise ValueError("invalid max_queue_size")
    timeout = bulkhead_timeout_or_raise(queue_timeout)
    judged_name = bulkhead_name_or_none(name)
    if judged_name is None:
        raise ValueError("invalid bulkhead name")
    return (max_concurrent, max_queue_size, timeout, judged_name)


def bulkhead_timeout_or_raise(value):
    if value is None:
        return None
    return _bounded_seconds(value, "bulkhead timeout")


def bulkhead_name_or_none(value) -> Optional[str]:
    """舱壁名一身份：大小写/全角/human: 折叠，影子拼写拒绝。

    database/DATABASE/全角曾是三个池，隔离静默失效。
    """
    judged = _token(value)
    return judged.casefold() if judged is not None else None


from src.common.policy_value import nonnegative_count_or_zero as _nonnegative_count_or_zero
bulkhead_count_or_zero = _nonnegative_count_or_zero  # sole authority (ci-other-cluster-b13)


def bulkhead_duration_or_zero(value: Any) -> float:
    """指标时长判定：exact 有限非负数，垃圾/inf/-0.0 读 0。"""
    if type(value) is int:
        return float(value) if 0 <= value <= 10 ** 12 else 0.0
    if type(value) is float and math.isfinite(value) and value > 0:
        return min(value, float(10 ** 12))
    return 0.0


def rules_container_or_raise(rules) -> list:
    """bulk-add 容器：exact 列表有界，evil 子类 len/iter 钩子拒绝。"""
    if type(rules) not in (list, tuple):
        raise ValueError("rules must be a list")
    if len(rules) > _MAX_RULES:
        raise ValueError("rules exceed limit")
    return list(rules)
