"""JSON 编解码小判定唯一权威（backend-five12 分片B 收敛）。

此前同一判断逐字散在多处：``_loads``（tasks.routines /
tasks.teach / workflow.store / model_hub.store，空/非法回落
fallback）、``_dumps``（tasks.routines / tasks.teach，
``ensure_ascii=False`` 直写）、``_json_safe_inputs``
（kernels.execution / gateway.ai_management，inputs 落盘前
强制可序列化）。本模块是唯一实现，各处保留原名别名导入。

刻意不并入：``workflow.store._dumps`` 与
``tasks.reminder_tool._dumps`` 带 ``default=str`` 与兜底，
语义不同；``permission_center.store._loads`` 属 PC 面，
本批不碰。
"""
from __future__ import annotations

import json
from typing import Any, Dict


def loads_or(text: Any, fallback: Any) -> Any:
    """JSON 文本 -> 对象；None/空串/非法一律回落 ``fallback``，绝不抛。"""
    if text is None or text == "":
        return fallback
    try:
        return json.loads(text)
    except (TypeError, ValueError):
        return fallback


def dumps_json(value: Any) -> str:
    """对象 -> JSON 文本（中文直写不转义）；不可序列化照常抛 TypeError。"""
    return json.dumps(value, ensure_ascii=False)


def json_safe_inputs(value: Any) -> Dict[str, Any]:
    """任务 inputs 随 JSON 落盘前强制可序列化；非 dict 按空处理。

    异常值降级为字符串；循环引用等 dumps 失败时逐值 str()，
    不能让整个快照因一个坏值写不进去。
    """
    if not isinstance(value, dict):
        return {}
    try:
        return json.loads(json.dumps(value, ensure_ascii=False, default=str))
    except (TypeError, ValueError):
        return {str(k): str(v) for k, v in value.items()}


__all__ = ["dumps_json", "json_safe_inputs", "loads_or", "merge_known_fields"]


def merge_known_fields(raw: Any, empty: Dict[str, Any]) -> Dict[str, Any]:
    """已知字段合并唯一权威（backend-five15）。

    gateway.totp / voice.voiceprint 的 ``_get_record`` 此前逐字
    复制同一判定：以空记录为底、只认已知键、未知键丢弃、raw
    非 dict 时回空记录。调用方传入各自的空记录副本与原始行。
    """
    record = empty
    if isinstance(raw, dict):
        for key in record:
            if key in raw:
                record[key] = raw[key]
    return record
