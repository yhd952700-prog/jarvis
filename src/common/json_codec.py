"""JSON 编解码唯一权威，单出口内双 Rust 底座分工。

Hughes 2026-12-19 令等触发的成熟代码也装（触发候选分片 C）：
orjson 3.13.0（MPL-2.0 AND (Apache-2.0 OR MIT)，未修改轮子，
文件级义务见 oss-registry）真装入生产面，与 pydantic-core
2.50.4（MIT）在本模块内分工、单一出口，不双权威：

- 序列化（``dumps_bytes``/``dumps_json``）：orjson 为主底座。
  实测 200 条中文记录载荷 dumps 约 3.0 倍于 pydantic-core、
  小载荷约 2.6 倍。orjson 契约外类型（Decimal/Path/set/
  int 键/64 位外大整数/嵌套 bytes）抛 TypeError 后回落
  pydantic-core 扩展类型域；未知类型/循环引用两底座都拒，
  统一抛 TypeError 保旧契约。回落只发生在 orjson 拒绝的
  扩展域，普通 JSON 值域只有一个序列化权威。
- 解析（``loads_json``/``loads_or``）：pydantic-core 唯一
  权威。实测其 loads 反快于 orjson（大载荷约 1.4 倍、小
  载荷约 2.6 倍），且 orjson loads 对大整数静默转 float
  丢精度、拒 NaN/Infinity 字面量——旧落盘数据语义以
  pydantic-core 为准，orjson 解析面不装。
- ``json_safe_inputs`` 降级语义（fallback=str）仍归
  pydantic-core，不随序列化主底座切换。

此前同一判断逐字散在多处（backend-five12 分片B 收敛）：
``_loads``（空/非法回落 fallback）、``_dumps``
（``ensure_ascii=False`` 直写）、``_json_safe_inputs``
（inputs 落盘前强制可序列化）。本模块是唯一实现，各处保留
原名别名导入；热面新调用一律走本出口，不再直用 stdlib json。

语义差（差分测试钉死）：
- 输出紧凑分隔（无空格），中文直写 UTF-8 不转义，与旧
  ``ensure_ascii=False`` 的可读性一致、字节更小，解析等价。
- 未知类型抛 TypeError，保旧契约；bytes/bytearray 顶层
  直抛 TypeError（两底座本会宽容/回落成字符串，不取）。
- datetime/date/UUID 由 orjson 原生序列化（带时区写
  ``+00:00`` 而非 pydantic 的 ``Z``，解析等价）；Decimal/
  Path/set 等经回落由 pydantic 序列化——底座能力面扩大，
  落盘面只会更少失败，不改变已成功数据的解析结果。
- NaN/Infinity 写出为 ``null``（orjson 严格 JSON 语义，
  NaN 字面量本非合法 JSON）；读入仍兼容旧 NaN/Infinity
  字面量（pydantic-core 解析面）。非法 JSON 抛 ValueError。
"""
from __future__ import annotations

from typing import Any, Dict

import orjson
import pydantic_core
from pydantic_core import from_json as _from_json
from pydantic_core import to_json as _to_json


def _raise_unserializable(value: Any) -> Any:
    raise TypeError(
        f"Object of type {type(value).__name__} is not JSON serializable"
    )


def engine_info() -> Dict[str, Any]:
    """Rust JSON 引擎健康面：双底座分工与版本，只读内存态。"""
    return {
        "status": "ok",
        "engine": "orjson+pydantic-core",
        "serialize_engine": "orjson",
        "serialize_version": orjson.__version__,
        "parse_engine": "pydantic-core",
        "parse_version": pydantic_core.__version__,
        "language": "rust",
        "version": orjson.__version__,
        "blocks_readiness": False,
        "display_status": "Rust JSON 引擎正常",
        "user_message": (
            "JSON 序列化由 orjson（Rust）底座承担，"
            "解析与扩展类型由 pydantic-core（Rust）底座承担。"
        ),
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
    """对象 -> JSON UTF-8 字节（热面直写）；未知类型抛 TypeError。

    orjson 主底座；其契约外扩展类型（Decimal/Path/set/int 键/
    大整数/嵌套 bytes）抛 TypeError 后回落 pydantic-core。
    未知类型与循环引用在回落面同样被拒，统一 TypeError。
    """
    if isinstance(value, (bytes, bytearray)):
        raise TypeError("bytes is not JSON serializable")
    try:
        return orjson.dumps(value)
    except TypeError:
        pass  # orjson 契约外类型域，交 pydantic-core 扩展面裁定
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
    "deep_merge",
    "merge_known_fields",
]


def deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """dict 深合并唯一权威（backend-five24）。

    gateway.main 配置层叠与 knowledge.embedding 此前逐字复制：
    override 的 dict 值与 base 同键 dict 递归合并，其余覆盖；
    不改 base，override 为 None 按空处理。
    """
    merged = dict(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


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
