"""JSON 编解码唯一权威，底座为 pydantic-core（Rust 引擎）。

Hughes 2026-12-19 令能加的引擎都加：本机无 cargo/rustc 自研
Rust 核心不现实，真收益面是已在锁内的 Rust-backed wheel。
pydantic-core 2.50.4（MIT，SBOM/许可清单在册）是 pydantic 的
Rust 核心，其 ``to_json``/``from_json`` 为成熟 JSON 编解码实现，
实测 200 条中文记录载荷 dumps 约 3 倍、loads 约 1.8 倍于 stdlib。

此前同一判断逐字散在多处（backend-five12 分片B 收敛）：
``_loads``（空/非法回落 fallback）、``_dumps``
（``ensure_ascii=False`` 直写）、``_json_safe_inputs``
（inputs 落盘前强制可序列化）。本模块是唯一实现，各处保留
原名别名导入；热面新调用一律走本出口，不再直用 stdlib json。

语义差（差分测试钉死）：
- 输出紧凑分隔（无空格），中文直写 UTF-8 不转义，与旧
  ``ensure_ascii=False`` 的可读性一致、字节更小，解析等价。
- 未知类型经 fallback 抛 TypeError，保旧契约；bytes/bytearray
  顶层直抛 TypeError（pydantic 本会宽容成字符串，不取）。
- datetime/Decimal/UUID/Path/set 等 pydantic 已知类型会被
  序列化（旧 stdlib 抛错）——这是底座能力面扩大，落盘面
  只会更少失败，不改变已成功数据的解析结果。
- NaN/Infinity 与 stdlib 同口径往返；非法 JSON 抛 ValueError。
"""
from __future__ import annotations

from typing import Any, Dict

import pydantic_core
from pydantic_core import from_json as _from_json
from pydantic_core import to_json as _to_json


def _raise_unserializable(value: Any) -> Any:
    raise TypeError(
        f"Object of type {type(value).__name__} is not JSON serializable"
    )


def engine_info() -> Dict[str, Any]:
    """Rust JSON 引擎健康面：底座与版本，只读内存态。"""
    return {
        "status": "ok",
        "engine": "pydantic-core",
        "language": "rust",
        "version": pydantic_core.__version__,
        "blocks_readiness": False,
        "display_status": "Rust JSON 引擎正常",
        "user_message": "JSON 编解码由 pydantic-core（Rust）底座承担。",
    }


def loads_json(text: Any) -> Any:
    """JSON 文本/字节 -> 对象；非法照常抛 ValueError/TypeError。"""
    return _from_json(text)


def loads_or(text: Any, fallback: Any) -> Any:
    """JSON 文本 -> 对象；None/空串/非法一律回落 ``fallback``，绝不抛。"""
    if text is None or text == "":
        return fallback
    try:
        return _from_json(text)
    except (TypeError, ValueError):
        return fallback


def dumps_bytes(value: Any) -> bytes:
    """对象 -> JSON UTF-8 字节（热面直写）；未知类型抛 TypeError。"""
    if isinstance(value, (bytes, bytearray)):
        raise TypeError("bytes is not JSON serializable")
    try:
        return _to_json(value, fallback=_raise_unserializable)
    except TypeError:
        raise
    except Exception as exc:  # 循环引用等序列化错误统一成 TypeError 契约
        raise TypeError(str(exc)) from exc


def dumps_json(value: Any) -> str:
    """对象 -> JSON 文本（中文直写不转义）；不可序列化照常抛 TypeError。"""
    return dumps_bytes(value).decode("utf-8")


def json_safe_inputs(value: Any) -> Dict[str, Any]:
    """任务 inputs 随 JSON 落盘前强制可序列化；非 dict 按空处理。

    异常值降级为字符串；循环引用等 dumps 失败时逐值 str()，
    不能让整个快照因一个坏值写不进去。
    """
    if not isinstance(value, dict):
        return {}
    try:
        return _from_json(_to_json(value, fallback=str))
    except (TypeError, ValueError):
        return {str(k): str(v) for k, v in value.items()}


__all__ = [
    "dumps_bytes",
    "dumps_json",
    "engine_info",
    "json_safe_inputs",
    "loads_json",
    "loads_or",
    "merge_known_fields",
]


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
