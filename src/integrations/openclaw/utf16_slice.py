"""UTF-16-safe slicing/truncation — adapter over the TS sole authority.

Provenance
----------
Upstream project : OpenClaw (openclaw/openclaw) @ 66c4daa
Upstream path    : packages/normalization-core/src/utf16-slice.ts
Copyright header : none in the source file; covered by the repository
                   root LICENSE (MIT, Copyright (c) 2026 OpenClaw
                   Foundation). The upstream root
                   THIRD_PARTY_NOTICES.md does not mention
                   utf16-slice or normalization-core.
License          : MIT; full text bundled verbatim as LICENSE.txt in
                   this package (see THIRD_PARTY_NOTICES.md).

Dual-engine ninety-ninth batch A (2026-12-21): the judgement
(trailing high-surrogate avoidance, negative indices counted in
UTF-16 code units, surrogate pairs never split, math.floor
limit, exceeds-limit check, marker reserve and Python rstrip
trim, old weird-type error order) was deleted from Python and
now lives only in ``sidecar/src/utf16-slice.ts``, reached via
``src/dual_engine/utf16_slice.py`` (IPC ``utf16.slice``). This
module keeps the former Python API shape and the rollback flag;
it contains no decision rules. Only typed facts cross IPC --
per-unit surrogate class, per-codepoint unit count and
Python-whitespace class, index/limit kind and value -- never
the text; unit ranges map back locally. Sidecar unavailable
raises — the caller reports the slicing as failed, never a
fabricated result (the channel caller keeps its documented
fail-open-to-original behaviour).

JavaScript string indices and lengths are UTF-16 code units;
Python strings are code points, so the fact extractor works
on the UTF-16 code-unit sequence (utf-16-le with
surrogatepass) to keep the upstream index contract exact.

Wired into channel outbound truncation in src/ai/channels.py
(Telegram 4096 / WhatsApp 1600 UTF-16 code units, default ON
since 2026-12-19, fail-open to sending the original text on
port error; channels themselves stay closed until Hughes
opens them).
"""

from __future__ import annotations

import struct
from typing import Any

from src.common.env_parse import env_flag

ENABLED_ENV = "JARVIS_OPENCLAW_UTF16_SLICE_ENABLED"


class OpenClawUtf16SliceDisabled(RuntimeError):
    """Raised when the utf16-slice port is used while flag is off."""


def utf16_slice_enabled() -> bool:
    """Default ON (2026-12-19 core fusion); explicit 0/false/no/off
    is the rollback to pre-wire behaviour."""
    return env_flag(ENABLED_ENV)


def _require_enabled() -> None:
    if not utf16_slice_enabled():
        raise OpenClawUtf16SliceDisabled(
            f"OpenClaw utf16-slice port is disabled "
            f"(set {ENABLED_ENV}=1 to enable)"
        )


def _units(text: str) -> list[int]:
    raw = text.encode("utf-16-le", "surrogatepass")
    return list(struct.unpack(f"<{len(raw) // 2}H", raw)) if raw else []


def _from_units(units: list[int]) -> str:
    raw = struct.pack(f"<{len(units)}H", *units) if units else b""
    return raw.decode("utf-16-le", "surrogatepass")


def _num(value: Any) -> dict[str, Any]:
    """Typed-fact extraction only; semantics are the TS core's."""
    if value is None:
        return {"kind": "none", "text": "", "type": "NoneType"}
    if isinstance(value, bool):
        return {"kind": "int", "text": str(int(value)), "type": "bool"}
    if isinstance(value, int):
        return {"kind": "int", "text": str(value), "type": "int"}
    if isinstance(value, float):
        return {"kind": "float", "text": repr(value), "type": "float"}
    return {"kind": "other", "text": "", "type": type(value).__name__}


def _facts(text: Any) -> dict[str, Any]:
    """Typed-fact extraction only; semantics are the TS core's."""
    if not isinstance(text, str):
        try:
            text_len = len(text)
            sized = True
        except TypeError:
            text_len = 0
            sized = False
        return {
            "unit_classes": [],
            "cp_units": [],
            "cp_space": [],
            "text_ok": False,
            "text_type": type(text).__name__,
            "text_sized": sized,
            "text_len": text_len,
        }
    unit_classes = [
        1 if 0xD800 <= unit <= 0xDBFF else 2 if 0xDC00 <= unit <= 0xDFFF else 0
        for unit in _units(text)
    ]
    return {
        "unit_classes": unit_classes,
        "cp_units": [2 if ord(ch) > 0xFFFF else 1 for ch in text],
        "cp_space": [1 if ch.isspace() else 0 for ch in text],
        "text_ok": True,
        "text_type": "str",
        "text_sized": True,
        "text_len": len(text),
    }


def _judge(mode: str, text: Any, **extra: Any) -> dict[str, Any]:
    from src.dual_engine import utf16_slice as contract

    params = {"mode": mode, **_facts(text), **extra}
    try:
        result = contract.default_client().call(
            "judge", contract.GLOBAL_SPACE, params
        )
    except Exception as exc:
        raise RuntimeError(
            "utf16 slice core unavailable: "
            f"{type(exc).__name__}") from None
    if not isinstance(result, dict):
        raise RuntimeError("utf16 slice core unavailable: bad verdict")
    return result


def _raise_for(plan: dict[str, Any], text: Any, values: dict[str, Any]) -> None:
    """Reproduce the deleted Python judgement's error surface."""
    code = plan.get("error")
    if not code:
        return
    tname = type(text).__name__
    if code == "text_encode":
        raise AttributeError(f"'{tname}' object has no attribute 'encode'")
    if code == "text_len":
        raise TypeError(f"object of type '{tname}' has no len()")
    if code == "avoid_compare":
        raise TypeError(
            "'<=' not supported between instances of "
            f"'{type(values['end']).__name__}' and "
            f"'{type(values['start']).__name__}'"
        )
    if code == "avoid_ge":
        raise TypeError(
            "'>=' not supported between instances of "
            f"'{type(values['end']).__name__}' and 'int'"
        )
    if code == "avoid_huge":
        raise IndexError("cannot fit 'int' into an index-sized integer")
    if code == "avoid_range":
        raise IndexError("list index out of range")
    if code in ("avoid_index", "slice_index"):
        raise TypeError("list indices must be integers or slices, not float")
    if code == "slice_slice":
        raise TypeError(
            "slice indices must be integers or None or have an "
            "__index__ method"
        )
    if code in ("start_compare", "end_compare"):
        value = values["start"] if code == "start_compare" else values["end"]
        raise TypeError(
            "'<' not supported between instances of "
            f"'{type(value).__name__}' and 'int'"
        )
    if code == "floor_nan":
        raise ValueError("cannot convert float NaN to integer")
    if code == "floor_overflow":
        raise OverflowError("cannot convert float infinity to integer")
    if code == "floor_type":
        value = values.get("floor_value")
        raise TypeError(
            f"must be real number, not {type(value).__name__}"
        )
    if code == "marker_compare":
        raise TypeError(
            "'<=' not supported between instances of 'int' and "
            f"'{type(values['max_len']).__name__}'"
        )
    if code == "marker_slice":
        raise TypeError(
            "slice indices must be integers or None or have an "
            "__index__ method"
        )
    if code == "reserve_sub":
        raise TypeError(
            "unsupported operand type(s) for -: "
            f"'{type(values['max_len']).__name__}' and "
            f"'{type(values['reserve']).__name__}'"
        )
    raise RuntimeError("utf16 slice core refused")


def avoid_trailing_high_surrogate_break(text: str, start: int, end: int) -> int:
    _require_enabled()
    try:
        avoid_le: bool | None = bool(end <= start)  # type: ignore[operator]
    except TypeError:
        avoid_le = None
    plan = _judge(
        "avoid", text, start=_num(start), end=_num(end), avoid_le=avoid_le
    )
    _raise_for(plan, text, {"start": start, "end": end})
    action = plan.get("action")
    if action == "end_minus_1":
        return end - 1
    if action == "end_plus_1":
        return end + 1
    return end


def slice_utf16_safe(input_text: str, start: int, end: int | None = None) -> str:
    _require_enabled()
    plan = _judge(
        "slice",
        input_text,
        start=_num(start),
        end=None if end is None else _num(end),
    )
    _raise_for(plan, input_text, {"start": start, "end": end})
    units = _units(input_text)
    return _from_units(units[int(plan["from"]):int(plan["to"])])


def truncate_utf16_safe(input_text: str, max_len: float) -> str:
    _require_enabled()
    plan = _judge("clip", input_text, max_len=_num(max_len))
    _raise_for(plan, input_text, {"floor_value": max_len})
    if plan.get("action") == "whole":
        return input_text
    units = _units(input_text)
    return _from_units(units[int(plan["from"]):int(plan["to"])])


def truncate_with_marker(
    value: str,
    max_len: int,
    *,
    marker: str,
    reserve: int,
    trim_end: bool,
) -> str:
    _require_enabled()
    plan = _judge(
        "marker",
        value,
        max_len=_num(max_len),
        reserve=_num(reserve),
        trim_end=bool(trim_end),
    )
    _raise_for(
        plan,
        value,
        {"max_len": max_len, "reserve": reserve, "floor_value": reserve},
    )
    if plan.get("action") == "whole":
        return value
    if plan.get("whole_prefix"):
        prefix = value[:int(plan["cp_to"])]
    else:
        units = _units(value)
        prefix = _from_units(units[int(plan["from"]):int(plan["to"])])
    return f"{prefix}{marker}"
