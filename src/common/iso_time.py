"""ISO8601 时间解析唯一权威（python-dateutil 探针 + TS 判定）。

旧面是 src 内 24 处手写 ``replace("Z", "+00:00")`` +
``datetime.fromisoformat``（19 个文件各写一份）。实测旧面两类缺陷：

- 拒绝合法 ISO8601：小写 ``z`` 后缀、序数日（``2026-353``）均抛
  ValueError，外部系统（Google Calendar、webhook、技能包）给出的
  合法时间戳会被误判为解析失败、按过期/无效 fail-closed 处理。
- ``replace`` 是全串替换而非后缀限定，口径靠每处手写自觉，
  24 份拷贝无单一判定点。

判定（parse 门、order-key 最旧塌缩与 naive 按 UTC、or-none
空/ValueError 塌缩与可选 UTC 盖章）唯一权威在 TS 核
``sidecar/src/iso-time-judgement.ts``（dual251 A，IPC ``iso.time``，
global_legacy 信封）；本模块只留薄适配：按旧序探针（isinstance、
strip 空、dateutil ``isoparse`` 尝试、tzinfo、truthiness/str()
强制），typed facts 进 IPC，时间戳原文/解析结果/epoch/异常原文
不进 IPC、本地回填，核心不可用 fail-closed。解析本身仍归
dateutil（已直接声明 >=2.9.0,<3.0.0、锁 2.9.0.post0、BSD-3-Clause）。

契约不变：

1. 去首尾空白后走 ``dateutil.parser.isoparse``。
2. naive 输入仍返回 naive——无时区按 UTC 还是本地归调用方既有
   逻辑，本出口不擅自盖时区。
3. 非法输入 fail-closed 抛 ValueError（dateutil ParserError 本就是
   ValueError 子类），绝不猜测修补：``2026/12/19``、
   ``Dec 19 2026`` 等非 ISO 串一律拒绝。

调用方保留各自错误契约：None 回落、过期 fail-closed、中文报错
均在调用方原处，不随本出口改变。内部存储的 ``isoformat()``
往返读回不在本面（那是自产自销的确定格式，非外部 ISO 输入）。
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from dateutil.parser import isoparse

from src.dual_engine.iso_time_judgement import judge


def _probe_parse(text: str):
    """isoparse 探针：返回 (parsed, error_kind, exception)。"""
    try:
        return isoparse(text), "none", None
    except ValueError as exc:
        return None, "value", exc
    except Exception as exc:  # noqa: BLE001 - 判定归 TS，原文本地回填
        return None, "other", exc


def parse_iso_datetime(value: str) -> datetime:
    """解析 ISO8601 时间字符串；非法抛 ValueError，空串同样拒绝。

    非字符串抛 TypeError（与旧 ``datetime.fromisoformat`` 一致）；
    需要空值/None 语义的调用方先自行判空。
    """
    facts: dict[str, Any] = {"phase": "parse", "is_str": isinstance(value, str)}
    parsed = None
    parse_exc = None
    strip_exc = None
    if facts["is_str"]:
        try:
            text = value.strip()
        except Exception as exc:  # noqa: BLE001 - 子类 hook 探针
            strip_exc = exc
            facts["error_source"] = "strip"
        else:
            facts["stripped_empty"] = not text
            if text:
                parsed, kind, parse_exc = _probe_parse(text)
                facts["parse_error_kind"] = kind
                facts["has_tz"] = bool(
                    parsed is not None and parsed.tzinfo is not None
                )
    verdict = judge("iso_time_judgement", facts)
    action = verdict.get("action")
    if action == "raise":
        raise strip_exc  # type: ignore[misc]
    if action == "error_type":
        raise TypeError(
            f"parse_iso_datetime() argument must be str, not {type(value).__name__}"
        )
    if action == "error_empty":
        raise ValueError("ISO datetime string is empty")
    if action == "raise_parse":
        raise parse_exc  # type: ignore[misc]
    return parsed  # type: ignore[return-value]


def iso_order_key(value: Any) -> tuple[int, float]:
    """ISO8601 时间戳的排序键（多机同步 LWW 判定唯一出口）。

    字符串直比在时区偏移/Z/naive 混排时判错（``10:00+08:00`` 字面
    大于 ``03:00Z``、实际更早），故一切「谁更新」判定走本键：
    可解析为 ``(1, epoch)``（naive 按 UTC——同步实体时间戳由
    ``isoformat()``/mtime 产生，无时区即 UTC 口径）；空/非法为
    ``(0, 0.0)`` 最旧，fail-closed 绝不覆盖可解析的本地版本。
    两边同为最旧时键相等，调用方按同刻冲突/identical 既有口径走。
    """
    facts: dict[str, Any] = {
        "phase": "order_key",
        "is_str": isinstance(value, str),
    }
    parsed = None
    parse_exc = None
    strip_exc = None
    if facts["is_str"]:
        try:
            text = value.strip()
        except Exception as exc:  # noqa: BLE001 - 子类 hook 探针
            strip_exc = exc
            facts["error_source"] = "strip"
        else:
            facts["stripped_empty"] = not text
            if text:
                parsed, kind, parse_exc = _probe_parse(text)
                facts["parse_error_kind"] = kind
                facts["has_tz"] = bool(
                    parsed is not None and parsed.tzinfo is not None
                )
    verdict = judge("iso_time_judgement", facts)
    action = verdict.get("action")
    if action == "raise":
        raise strip_exc  # type: ignore[misc]
    if action == "oldest":
        return (0, 0.0)
    if action == "raise_parse":
        raise parse_exc  # type: ignore[misc]
    if verdict.get("stamp_utc"):
        parsed = parsed.replace(tzinfo=UTC)  # type: ignore[union-attr]
    return (1, parsed.timestamp())  # type: ignore[union-attr]


def _or_none(value: Any, *, want_utc: bool) -> datetime | None:
    facts: dict[str, Any] = {"phase": "or_none", "want_utc": want_utc}
    parsed = None
    parse_exc = None
    probe_exc = None
    try:
        text = str(value or "").strip()
    except Exception as exc:  # noqa: BLE001 - truthiness/str() 探针
        probe_exc = exc
        facts["error_source"] = "coerce"
    else:
        facts["coerced_empty"] = not text
        if text:
            parsed, kind, parse_exc = _probe_parse(text)
            facts["parse_error_kind"] = kind
            facts["has_tz"] = bool(
                parsed is not None and parsed.tzinfo is not None
            )
    verdict = judge("iso_time_judgement", facts)
    action = verdict.get("action")
    if action == "raise":
        raise probe_exc  # type: ignore[misc]
    if action == "none":
        return None
    if action == "raise_parse":
        raise parse_exc  # type: ignore[misc]
    if verdict.get("stamp_utc"):
        parsed = parsed.replace(tzinfo=UTC)  # type: ignore[union-attr]
    return parsed


def iso_epoch_or_none(value: Any) -> float | None:
    """ISO 文本 -> epoch 秒，空/非法回落 None（tz-sweep）。

    naive 按 UTC（与 :func:`iso_order_key` 同口径，本仓落盘口径）；
    直接 ``parse_iso_datetime(...).timestamp()`` 会把 naive 按本机
    时区读，整点偏移数小时。判定复用 iso_order_key 唯一权威，
    本出口只把最旧哨兵翻成 None。
    """
    key = iso_order_key(value)
    return key[1] if key[0] else None


def parse_iso_or_none(value: Any) -> datetime | None:
    """ISO 文本 -> datetime，空/非法回落 None（backend-five17）。

    此前 gateway.skill_runtime / observability.death_report 各写
    一份；kernels.execution journal 的 fromisoformat 版刻意分离
    （自产 isoformat 往返面）。
    """
    return _or_none(value, want_utc=False)


def parse_iso_utc_or_none(value: Any) -> datetime | None:
    """ISO 文本 -> aware datetime，空/非法回落 None（backend-five23）。

    此前 gateway.account_memory / gateway.recovery_handoff 各写
    一份 _parse_time：naive 输入按 UTC 盖时区（与 parse_iso_or_none
    保留 naive 的口径不同，刻意分开两个出口）。
    """
    return _or_none(value, want_utc=True)
