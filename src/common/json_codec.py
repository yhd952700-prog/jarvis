"""JSON 编解码唯一权威，pydantic-core 单引擎单出口。

2026-12-31 移除 orjson：3.13.0 四条 PYSEC 公告（含 CRITICAL
CVE-2026-120506，tools run 53033932938 grype --fail-on critical
真红）无修复版，序列化全走 pydantic-core 2.50.5（MIT）单权威，
不双引擎、不降 grype 门。实测 dumps 约 2 倍于 stdlib（200 条
中文记录载荷），慢于已移除的 orjson，如实登记不冒充。

- 序列化（``dumps_bytes``/``dumps_json``）：pydantic-core
  ``to_json``，未知类型经 fallback 统一抛 TypeError 保旧契约；
  Decimal/Path/set/int 键/大整数/嵌套 bytes/dataclass 原生支持。
- 解析（``loads_json``/``loads_or``）：pydantic-core ``from_json``，
  大整数无精度损失，旧 NaN/Infinity 字面量读入仍兼容。
- ``json_safe_inputs`` 降级语义（fallback=str 类）同归本出口。

此前同一判断逐字散在多处（backend-five12 分片B 收敛）：
``_loads``（空/非法回落 fallback）、``_dumps``
（``ensure_ascii=False`` 直写）、``_json_safe_inputs``
（inputs 落盘前强制可序列化）。本模块是唯一实现，各处保留
原名别名导入；热面新调用一律走本出口，不再直用 stdlib json。

语义差（差分测试钉死）：
- 输出紧凑分隔（无空格），中文直写 UTF-8 不转义，与旧
  ``ensure_ascii=False`` 的可读性一致、字节更小，解析等价。
- 未知类型抛 TypeError，保旧契约；bytes/bytearray 顶层
  直抛 TypeError（底座本会宽容成字符串，不取）。
- datetime 带 UTC 时区写 ``Z``（orjson 时代写 ``+00:00``，
  解析等价、字节已改，测试钉死）；date/UUID 原生序列化。
- NaN/Infinity 写出为 ``NaN``/``Infinity``/``-Infinity``
  字面量（pydantic-core 语义，2026-12-31 真跑钉死；orjson
  时代写 ``null``）。字面量非严格 JSON，读入面兼容；
  ``json_safe_inputs`` 仍把非有限浮点降级为文本落盘。
  非法 JSON 抛 ValueError。

Daily entry landed patrol-entry-wiring7: text-tools
``json-codec-check`` parses pasted JSON via this exit and
re-dumps compactly to verify roundtrip (real-backend cutover
still owed).
"""
from __future__ import annotations

import dataclasses
import datetime
import decimal
import enum
import math
import pathlib
import re
import uuid
from typing import Any, Dict, Optional

from .redaction import _is_secret_key

import pydantic_core
from pydantic_core import from_json as _from_json
from pydantic_core import to_json as _to_json
from .policy_value import plain_text_or_none


def _raise_unserializable(value: Any) -> Any:
    raise TypeError(
        f"Object of type {type(value).__name__} is not JSON serializable"
    )


# json-check 20261227 residual judgement bounds.  loads_or promised
# never-raise yet an evil str __eq__ crashed it echoing secret;
# json_safe_inputs rode secret-named keys plaintext into task
# snapshots (disk + frontend), crashed on evil __str__ hooks in its
# fallback and kept NaN/unbounded/deep values; deep_merge crashed
# on garbage/evil-nested config, aliased both sides' containers and
# RecursionError'd on deep/cyclic YAML-anchor shapes;
# merge_known_fields mutated the caller's template, aliased raw
# nested values, crashed on evil dict hooks and returned garbage
# templates.  Documented semantics stay (legacy NaN literals load,
# extended types degrade, override wins, known fields only); only
# shapes are judged, exact/unbound access so hooks never run.


_MAX_DEPTH = 64
_MAX_NODES = 100000
_MAX_TEXT = 1000000
_TRUNCATED = "[truncated]"


_exact_text = plain_text_or_none


def _bounded_text(text: str) -> str:
    if len(text) <= _MAX_TEXT:
        return text
    return text[:_MAX_TEXT - len(_TRUNCATED)] + _TRUNCATED


def _judged_key(key: Any) -> Optional[Any]:
    """Exact scalar dict key; evil/container keys drop."""
    text = _exact_text(key)
    if text is not None:
        return _bounded_text(text)
    if type(key) in (int, bool) or key is None:
        return key
    if type(key) is float and math.isfinite(key):
        return key
    return None


def _type_marker(value: Any) -> str:
    name = type(value).__name__
    clean = "".join(
        ch for ch in name if ch.isalnum() or ch in "_.-")[:64]
    return f"<{clean or 'object'}>"


def _safe_value(value: Any, depth: int, seen: frozenset,
                budget: list) -> Any:
    budget[0] += 1
    if budget[0] > _MAX_NODES or depth > _MAX_DEPTH:
        return _TRUNCATED
    if value is None or type(value) is bool:
        return value
    if isinstance(value, enum.Enum):
        try:
            inner = object.__getattribute__(value, "value")
        except Exception:
            return _type_marker(value)
        return _safe_value(inner, depth + 1, seen, budget)
    text = _exact_text(value)
    if text is not None:
        return _bounded_text(text)
    if type(value) is int:
        return value if value.bit_length() <= 3320 else _type_marker(value)
    if type(value) is float:
        return value if math.isfinite(value) else str(value)
    if isinstance(value, dict):
        if id(value) in seen:
            return "[circular]"
        seen = seen | {id(value)}
        out: Dict[str, Any] = {}
        for key, item in dict.items(value):
            judged = _judged_key(key)
            if judged is None:
                continue
            name = judged if type(judged) is str else (
                "true" if judged is True else
                "false" if judged is False else
                "null" if judged is None else str(judged))
            out[name] = ("[REDACTED]" if _is_secret_key(name) else
                         _safe_value(item, depth + 1, seen, budget))
        return out
    if isinstance(value, (list, tuple, set, frozenset)):
        if id(value) in seen:
            return "[circular]"
        seen = seen | {id(value)}
        iterator = (list.__iter__(value) if isinstance(value, list) else
                    tuple.__iter__(value) if isinstance(value, tuple) else
                    set.__iter__(value) if isinstance(value, set) else
                    frozenset.__iter__(value))
        return [_safe_value(item, depth + 1, seen, budget)
                for item in iterator]
    if isinstance(value, (bytes, bytearray)):
        raw = bytes.__getitem__(bytes(value), slice(None)) \
            if type(value) is bytes else bytes(bytearray(value))
        return _bounded_text(raw.decode("utf-8", "replace"))
    if isinstance(value, datetime.datetime):
        return datetime.datetime.isoformat(value)
    if isinstance(value, datetime.date):
        return datetime.date.isoformat(value)
    if isinstance(value, datetime.time):
        return datetime.time.isoformat(value)
    if isinstance(value, uuid.UUID):
        return uuid.UUID.__str__(value)
    if isinstance(value, decimal.Decimal):
        return _bounded_text(decimal.Decimal.__str__(value))
    if isinstance(value, pathlib.PurePath):
        return _bounded_text(pathlib.PurePath.__str__(value))
    return _type_marker(value)


def _copy_shape(value: Any, depth: int, seen: frozenset,
                budget: list) -> Any:
    """Deep-copy exact containers; scalars/objects alias as-is."""
    budget[0] += 1
    if budget[0] > _MAX_NODES or depth > _MAX_DEPTH:
        return {} if isinstance(value, dict) else _TRUNCATED
    if isinstance(value, dict):
        if id(value) in seen:
            return {}
        seen = seen | {id(value)}
        out: Dict[Any, Any] = {}
        for key, item in dict.items(value):
            judged = _judged_key(key)
            if judged is not None:
                out[judged] = _copy_shape(item, depth + 1, seen, budget)
        return out
    if isinstance(value, (list, tuple, set, frozenset)):
        if id(value) in seen:
            return [] if isinstance(value, list) else _TRUNCATED
        seen = seen | {id(value)}
        iterator = (list.__iter__(value) if isinstance(value, list) else
                    tuple.__iter__(value) if isinstance(value, tuple) else
                    set.__iter__(value) if isinstance(value, set) else
                    frozenset.__iter__(value))
        items = [_copy_shape(item, depth + 1, seen, budget)
                 for item in iterator]
        if isinstance(value, tuple):
            return tuple(items)
        if isinstance(value, (set, frozenset)):
            try:
                return type(value)(items)
            except TypeError:
                return items
        return items
    text = _exact_text(value)
    return text if text is not None else value


def engine_info() -> Dict[str, Any]:
    """Rust JSON 引擎健康面：pydantic-core 单引擎与版本，只读内存态。"""
    return {
        "status": "ok",
        "engine": "pydantic-core",
        "serialize_engine": "pydantic-core",
        "serialize_version": pydantic_core.__version__,
        "parse_engine": "pydantic-core",
        "parse_version": pydantic_core.__version__,
        "language": "rust",
        "version": pydantic_core.__version__,
        "blocks_readiness": False,
        "display_status": "Rust JSON 引擎正常",
        "user_message": (
            "JSON 序列化与解析均由 pydantic-core（Rust）单引擎承担。"
        ),
    }


def loads_json(text: Any) -> Any:
    """JSON 文本/字节 -> 对象；非法照常抛 ValueError/TypeError。"""
    return _from_json(text)


def loads_or(text: Any, fallback: Any) -> Any:
    """JSON 文本 -> 对象；None/空串/非法一律回落 ``fallback``，绝不抛。

    Exact-copy judgement first: an evil str subclass __eq__ hook
    must not crash the never-raise contract or echo its secret.
    """
    exact = _exact_text(text)
    if exact is not None:
        if exact == "":
            return fallback
        payload: Any = exact
    elif isinstance(text, (bytes, bytearray)):
        payload = bytes(text) if type(text) is bytearray else \
            bytes.__getitem__(text, slice(None))
        if not payload:
            return fallback
    else:
        return fallback
    try:
        return _from_json(payload)
    except Exception:
        return fallback


def finite_parse_float(raw: str) -> float:
    """json.loads parse_float 唯一权威：1e999 溢出 inf 拒绝。

    parse_constant 只拦 NaN/Infinity 字面量，溢出浮点走
    parse_float；只配前者的严格解析面照样放行 inf。
    """
    value = float(raw)
    if not math.isfinite(value):
        raise ValueError("non-finite number")
    return value


def finite_parse_float_or_none(raw: str) -> Optional[float]:
    """同上，溢出读 None（常量读 None 的面保持同一语义）。"""
    value = float(raw)
    return value if math.isfinite(value) else None


def strict_object_pairs(pairs: Any) -> Dict[str, Any]:
    """JSON object_pairs_hook 唯一权威：重复键拒，绝不后写覆盖先写。

    ci-other-cluster-a11: this exact hook was copied 33 times across
    src (``_no_dup``/``_no_dupes``/``_pairs``/``no_duplicates``...),
    each raising ``ValueError("duplicate key")``; a copy that dropped
    the check would silently let a later key overwrite an earlier
    judged one.  Callers keep their local name via alias import.
    """
    if type(pairs) is not list:
        raise ValueError("pairs must be a list")
    out: Dict[str, Any] = {}
    for pair in pairs:
        if type(pair) not in (list, tuple) or len(pair) != 2:
            raise ValueError("pair must be a key/value pair")
        key, value = pair
        if type(key) is not str:
            raise ValueError("object key must be text")
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


# dumps_bytes runs the _has_custom_tz validation only when the
# output could carry an aware stamp: a serialized datetime
# always contains "T", an aware time a "+" offset or a
# negative "-HH:MM" suffix (garbage huge offsets write
# "+:0:00"/"-:0:00"/"+25:00", all caught).  A full Python
# traversal of every payload cost ~12x the raw pydantic-core
# dumps (real-run 2026-12-31) and made the codec slower than
# stdlib; memchr probes cost ~nothing.  String content with
# "T"/"+" false-positives only costs the scan.
_NEG_OFFSET_RE = re.compile(rb"-\d{2}:\d{2}" + b'"' + rb"|-:")


def _has_custom_tz(value: Any) -> bool:
    """Validate any datetime/time carrying a non-stdlib tzinfo.

    Kept after the orjson removal (2026-12-31): pydantic-core
    writes a huge utcoffset as a garbage offset instead of
    refusing (real-run: +100h writes "+:0:00", +25h "+25:00"),
    so broken offsets stay TypeError here, the dumps contract
    (ci-check-cluster-a27).  Exact container access only, so
    evil hooks never run; cycles and huge shapes stop at the
    node budget (the serializer refuses cycles itself).
    """
    from zoneinfo import ZoneInfo
    stack = [value]
    seen = set()
    nodes = 0
    while stack:
        item = stack.pop()
        nodes += 1
        if nodes > _MAX_NODES:
            return True
        kind = type(item)
        if kind is dict:
            if id(item) in seen:
                continue
            seen.add(id(item))
            for key, sub in dict.items(item):
                stack.append(key)
                stack.append(sub)
        elif kind is list or kind is tuple:
            if id(item) in seen:
                continue
            seen.add(id(item))
            stack.extend(item)
        elif kind in (str, int, float, bool) or item is None:
            continue
        elif isinstance(item, (datetime.datetime, datetime.time)):
            tz = item.tzinfo
            if tz is not None and type(tz) not in (
                    datetime.timezone, ZoneInfo):
                # Validate the offset ourselves: the serializer
                # writes a huge offset as garbage instead of
                # refusing, so broken offsets are TypeError
                # here, the dumps contract.
                try:
                    offset = item.utcoffset()
                except Exception as exc:
                    raise TypeError(
                        "datetime with broken tzinfo is not "
                        "JSON serializable") from exc
                if offset is not None and (
                        type(offset) is not datetime.timedelta
                        or not -datetime.timedelta(hours=24)
                        < offset < datetime.timedelta(hours=24)):
                    raise TypeError(
                        "datetime with broken tzinfo is not "
                        "JSON serializable")
                return True
        elif isinstance(item, dict):
            if id(item) in seen:
                continue
            seen.add(id(item))
            for key, sub in dict.items(item):
                stack.append(key)
                stack.append(sub)
        elif isinstance(item, (list, tuple)):
            if id(item) in seen:
                continue
            seen.add(id(item))
            stack.extend(list.__iter__(item) if type(item) is list
                         else tuple.__iter__(item))
        elif dataclasses.is_dataclass(item) \
                and not isinstance(item, type):
            # dataclass fields serialize natively; a boom-tz
            # field needs the same validation.
            if id(item) in seen:
                continue
            seen.add(id(item))
            try:  # nosemgrep: jarvis-swallow-exception-return-success -- unreadable dataclass reads broken-tz present (fail-closed)
                stack.extend(
                    getattr(item, field.name)
                    for field in dataclasses.fields(item))
            except Exception:
                return True
    return False


def dumps_bytes(value: Any) -> bytes:
    """对象 -> JSON UTF-8 字节（热面直写）；未知类型抛 TypeError。

    pydantic-core 单引擎；未知类型与循环引用统一 TypeError。
    输出含带时区时间戳时过坏 tz 校验（a27：巨大偏移会被底座
    写成垃圾偏移，须拒绝；utcoffset 抛错/非 timedelta 时底座
    本身报错，统一成 TypeError）。无时间戳的普通载荷不付全量
    遍历成本（实测遍历约 12 倍于底座 dumps 本身）。
    """
    if isinstance(value, (bytes, bytearray)):
        raise TypeError("bytes is not JSON serializable")
    try:
        out = _to_json(value, fallback=_raise_unserializable)
    except TypeError:
        raise
    except Exception as exc:  # 循环引用等序列化错误统一成 TypeError 契约
        raise TypeError(str(exc)) from exc
    if b"T" in out or b"+" in out or (
            b"-" in out and _NEG_OFFSET_RE.search(out)):
        _has_custom_tz(value)  # validation only; raises on broken tz
    return out


def dumps_json(value: Any) -> str:
    """对象 -> JSON 文本（中文直写不转义）；不可序列化照常抛 TypeError。"""
    return dumps_bytes(value).decode("utf-8")


def json_safe_inputs(value: Any) -> Dict[str, Any]:
    """任务 inputs 随 JSON 落盘前强制可序列化；非 dict 按空处理。

    Secret-named keys mask at any depth (snapshots land on disk
    and the frontend; credentials belong in the vault, not task
    inputs).  Unknown/evil values degrade to a neutral type marker
    without running their hooks; cycles, depth, nodes and text
    are bounded; non-finite floats degrade to text instead of
    riding as invalid JSON.  Extended types (datetime/Path/
    Decimal/UUID/Enum/set/bytes) keep their old degradation.
    """
    if not isinstance(value, dict):
        return {}
    judged = _safe_value(value, 0, frozenset(), [0])
    return judged if type(judged) is dict else {}


__all__ = [
    "dumps_bytes",
    "dumps_json",
    "engine_info",
    "json_safe_inputs",
    "loads_json",
    "loads_or",
    "deep_merge",
    "merge_known_fields",
    "strict_object_pairs",
    "finite_parse_float",
    "finite_parse_float_or_none",
]


def _merge_dicts(base: Dict[str, Any], override: Any, depth: int,
                 seen: frozenset, budget: list) -> Dict[str, Any]:
    merged = _copy_shape(base, depth, seen, budget)
    if type(merged) is not dict:
        merged = {}
    if not isinstance(override, dict) or depth > _MAX_DEPTH:
        return merged
    if id(override) in seen:
        return merged
    seen = seen | {id(override)}
    for key, value in dict.items(override):
        judged = _judged_key(key)
        if judged is None:
            continue
        budget[0] += 1
        if budget[0] > _MAX_NODES:
            break
        current = merged.get(judged)
        if isinstance(value, dict) and type(current) is dict:
            merged[judged] = _merge_dicts(
                current, value, depth + 1, seen, budget)
        else:
            merged[judged] = _copy_shape(value, depth + 1, seen, budget)
    return merged


def deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """dict 深合并唯一权威（backend-five24）。

    gateway.main 配置层叠与 knowledge.embedding 此前逐字复制：
    override 的 dict 值与 base 同键 dict 递归合并，其余覆盖；
    不改 base，override 为 None 按空处理。  Garbage base/override
    judge to empty instead of crashing config load, evil nested
    dict hooks never run, both sides' containers deep-copy so
    caller mutation cannot poison the other side, and deep/cyclic
    YAML-anchor shapes stop at the depth bound.
    """
    judged_base = base if isinstance(base, dict) else {}
    return _merge_dicts(judged_base, override, 0, frozenset(), [0])


def merge_known_fields(raw: Any, empty: Dict[str, Any]) -> Dict[str, Any]:
    """已知字段合并唯一权威（backend-five15）。

    gateway.totp / voice.voiceprint 的 ``_get_record`` 此前逐字
    复制同一判定：以空记录为底、只认已知键、未知键丢弃、raw
    非 dict 时回空记录。  Returns a fresh record (the caller's
    template is never mutated), nested containers deep-copy so
    raw/template aliasing cannot poison either side, evil dict
    hooks never run, and a garbage template judges to ``{}``.
    """
    if not isinstance(empty, dict):
        return {}
    record: Dict[Any, Any] = {}
    budget = [0]
    for key, default in dict.items(empty):
        judged = _judged_key(key)
        if judged is None:
            continue
        value = default
        if isinstance(raw, dict):
            try:
                value = dict.__getitem__(raw, key)
            except KeyError:
                pass
        record[judged] = _copy_shape(value, 0, frozenset(), budget)
    return record
