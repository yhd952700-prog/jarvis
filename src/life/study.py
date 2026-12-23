"""学习辅导薄切片（生活组 B33，140cov 裁定 F）。

Anki AGPL-3.0 外部工具、Moodle GPL-3.0、Kolibri MIT 均不嵌入、
不建第二 LMS；只借间隔重复算法思想（SM-2 公开算法，确定性
本地实现）：卡片/牌组、到期队列、0-5 评分推进间隔与难度
因子。辅导内容生成归模型+证据链，本模块只管复习调度。

判定唯一权威是 TS 核心
``sidecar/src/life-study-judgement.ts``
（双引擎 215A 真移植，判定形态 Paperclip MIT
validators，IPC ``life.study``）：space 门、
deck/front/back 文本门（空与截断上限）、today
日期门、quality 评分门、卡片存在门、SM-2
reps/interval/ease 推进与 due 日计算、到期队列
行选取与排序选取。此前 Python 判定已删，本模块
只做分阶段探针适配保旧序短路：space、deck、
front、back、day（add）；space、day、due 行、
sort（due）；space、quality、day、card 行、
transition（grade）。typed facts 进 IPC（探针
结果、日期切片、数值事实），space/deck/front/
back 原文不进 IPC，值与错误文案本地回填，JSON
存储执行留 Python 数据面。信封为调用方真
Space；无效 Space 主张走 global_legacy 信封由
TS 核心裁定旧错误。核心不可用上抛 fail-closed，
绝不本地编造判定。冷路径（gateway/life_api
学习端点）。

怪癖保：文本先 strip 再判空、超长静默截断不
拒绝；日期文本先切十字符再解析（ISO 日期时间
按日期前缀解析、紧凑/ISO 周形式照旧可解析）；
bool 评分即使是 int 子类也照旧通过；lapse 不读
存量 reps/interval，passing 先读 reps 再读
interval/ease；Python round 半偶、max 对 NaN
保下限；探针错误只在旧判定抛出处按旧序抛。
"""
from __future__ import annotations

import math
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from src.life._common import LifeError, _lock, load, save

_NAME, _ENV = "life-study.json", "JARVIS_LIFE_STUDY_STORE"
_MISSING = object()


def _judge(method: str, envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.life_study_judgement import judge

    verdict = judge(method, envelope, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"life study probe {source} failed "
            "without a captured error")
    return verdict


def _space_gate(method: str, space_id: Any) -> tuple[str, Any]:
    """Probe the legacy require_space coercion in
    order; the TS core decides the refusal. An
    invalid claim travels under global_legacy."""
    from src.dual_engine.life_study_judgement import GLOBAL_SPACE

    errors: dict[str, BaseException] = {}
    space: Any = ""
    kind = "blank"
    try:
        space = str(space_id or "").strip()
        kind = "ok" if space else "blank"
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["space_probe"] = exc
    envelope = (str.__str__(space)
                if kind == "ok" and isinstance(space, str)
                else GLOBAL_SPACE)
    verdict = _judge(
        method, envelope,
        {"phase": "space", "space_kind": kind,
         "error_source": "space_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_space":
        raise LifeError(
            "必须带 space_id（Space 隔离，fail-closed）")
    return envelope, space


def _text_gate(method: str, envelope: str, value: Any,
               field: str, label: str) -> Any:
    """Probe the legacy require_text coercion in
    order (truthiness, str, strip, empty bool);
    the TS core owns the per-field truncation
    limit and decides the empty refusal."""
    errors: dict[str, BaseException] = {}
    text: Any = ""
    empty = True
    try:
        text = str(value or "").strip()
        empty = not text
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["text_probe"] = exc
    verdict = _judge(
        method, envelope,
        {"phase": "text", "field": field, "empty": empty,
         "error_source": "text_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_text_empty":
        raise LifeError(f"{label} 不能为空")
    return text[:verdict.get("limit")]


def _day_gate(method: str, envelope: str,
              value: Any) -> tuple[date, str]:
    """Probe the legacy parse_day coercion in order
    (str, strip, ten-character slice); the TS core
    parses the slice and decides the refusal. A
    probe error the legacy parser caught refuses
    as an illegal date, anything else re-raises."""
    errors: dict[str, BaseException] = {}
    sliced: Any = None
    caught = False
    try:
        sliced = str(value).strip()[:10]
        if not isinstance(sliced, str):
            date.fromisoformat(sliced)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["day_probe"] = exc
        caught = isinstance(exc, (ValueError, AttributeError))
        sliced = None
    verdict = _judge(
        method, envelope,
        {"phase": "day",
         "sliced": (str.__str__(sliced)
                    if isinstance(sliced, str) else None),
         "caught": caught,
         "error_source": "day_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_day":
        raise LifeError(f"今天 非法（须 ISO 日期）: {value!r}")
    parsed = date(verdict["year"], verdict["month"], verdict["day"])
    return parsed, verdict["iso"]


def _quality_gate(envelope: str, quality: Any) -> int:
    """Probe the legacy quality gate in or-chain
    order: isinstance int (bool passes), then the
    range comparison only when that passes."""
    errors: dict[str, BaseException] = {}
    is_int = isinstance(quality, int)
    in_range = None
    if is_int:
        try:
            in_range = bool(0 <= quality <= 5)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["quality_probe"] = exc
    verdict = _judge(
        "grade", envelope,
        {"phase": "quality", "is_int": is_int,
         "in_range": in_range,
         "error_source": "quality_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_quality":
        raise LifeError("评分须 0-5 整数")
    return int.__int__(quality)


def _num_fact(value: Any, key: str) -> dict[str, Any]:
    """Typed numeric fact for a stored card field;
    corrupt stored kinds travel by kind name only."""
    if value is _MISSING:
        return {"kind": f"missing:{key}", "value": None,
                "special": None}
    if isinstance(value, bool):
        return {"kind": "bool", "value": 1 if value else 0,
                "special": None}
    if isinstance(value, int):
        return {"kind": "int", "value": str(int.__int__(value)),
                "special": None}
    if isinstance(value, float):
        number = float.__float__(value)
        if math.isnan(number):
            return {"kind": "float", "value": None, "special": "nan"}
        if math.isinf(number):
            return {"kind": "float", "value": None,
                    "special": "inf" if number > 0 else "-inf"}
        return {"kind": "float", "value": number, "special": None}
    kind = {str: "str", type(None): "none", list: "list",
            dict: "dict"}.get(type(value), type(value).__name__)
    return {"kind": kind, "value": None, "special": None}


def _num_value(fact: dict[str, Any]) -> Any:
    if fact["kind"] == "int":
        return int(fact["value"])
    if fact["special"] == "nan":
        return float("nan")
    if fact["special"] == "inf":
        return float("inf")
    if fact["special"] == "-inf":
        return float("-inf")
    return float(fact["value"])


_KIND_NAMES = {"str": "str", "none": "NoneType",
               "list": "list", "dict": "dict"}


def _raise_transition(verdict: dict[str, Any]) -> None:
    """Render a TS transition refusal with the exact
    legacy Python error type and message."""
    action = verdict.get("action")
    if action == "raise_key":
        raise KeyError(verdict.get("key"))
    if action == "raise_overflow":
        if verdict.get("op") == "due_timedelta":
            raise OverflowError(
                f"days={verdict.get('days')}; "
                "must have magnitude <= 999999999")
        messages = {
            "due": "date value out of range",
            "due_c_int": "Python int too large to convert to C int",
            "repeat_index":
                "cannot fit 'int' into an index-sized integer",
            "int_to_float": "int too large to convert to float",
            "round_inf": "cannot convert float infinity to integer",
        }
        raise OverflowError(messages[str(verdict.get("op"))])
    if action == "raise_value":
        raise ValueError("cannot convert float NaN to integer")
    if action == "raise_type":
        op = verdict.get("op")
        kind = str(verdict.get("kind"))
        name = _KIND_NAMES.get(kind, kind)
        if op == "reps_add":
            if kind == "str":
                raise TypeError(
                    'can only concatenate str (not "int") to str')
            if kind == "list":
                raise TypeError("'int' object is not iterable")
            raise TypeError(
                "unsupported operand type(s) for +=: "
                f"'{name}' and 'int'")
        if op == "ease_add":
            if kind in ("str", "list"):
                raise TypeError(
                    f'can only concatenate {kind} '
                    f'(not "float") to {kind}')
            raise TypeError(
                "unsupported operand type(s) for +: "
                f"'{name}' and 'float'")
        if op == "interval_mul":
            other = str(verdict.get("other"))
            other_name = _KIND_NAMES.get(other, other)
            if kind in ("str", "list") and other in ("int", "bool"):
                raise TypeError(
                    f"type {kind} doesn't define __round__ method")
            if other in ("str", "list") and kind in ("int", "bool"):
                raise TypeError(
                    f"type {other} doesn't define __round__ method")
            if kind in ("str", "list"):
                raise TypeError(
                    "can't multiply sequence by non-int "
                    f"of type '{other_name}'")
            if other in ("str", "list"):
                raise TypeError(
                    "can't multiply sequence by non-int "
                    f"of type '{name}'")
            raise TypeError(
                "unsupported operand type(s) for *: "
                f"'{name}' and '{other_name}'")
    raise TypeError(f"unknown life study verdict: {verdict!r}")


def add_card(*, space_id: str, deck: str, front: str, back: str,
             today: str, path: Optional[Path] = None) -> Dict[str, Any]:
    envelope, space = _space_gate("add_card", space_id)
    card_id = uuid4().hex[:12]
    deck_text = _text_gate("add_card", envelope, deck, "deck", "牌组")
    front_text = _text_gate(
        "add_card", envelope, front, "front", "正面")
    back_text = _text_gate("add_card", envelope, back, "back", "背面")
    _parsed, due = _day_gate("add_card", envelope, today)
    card = {"id": card_id, "space_id": space,
            "deck": deck_text, "front": front_text, "back": back_text,
            "ease": 2.5, "interval_days": 0, "reps": 0,
            "due": due}
    with _lock:
        state = load(_NAME, _ENV, "cards", path)
        state["cards"].append(card)
        save(_NAME, _ENV, state, path)
    return dict(card)


def due_queue(*, space_id: str, today: str,
              path: Optional[Path] = None) -> List[Dict[str, Any]]:
    envelope, space = _space_gate("due_queue", space_id)
    _parsed, now = _day_gate("due_queue", envelope, today)
    rows = []
    for candidate in load(_NAME, _ENV, "cards", path)["cards"]:
        errors: dict[str, BaseException] = {}
        selected = False
        try:
            selected = bool(
                candidate.get("space_id") == space
                and candidate.get("due", "") <= now)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["due_probe"] = exc
        verdict = _judge(
            "due_queue", envelope,
            {"phase": "due_row", "selected": selected,
             "error_source": "due_probe" if errors else None},
            errors)
        if verdict.get("action") == "include":
            rows.append(dict(candidate))
    _judge("due_queue", envelope,
           {"phase": "due_sort", "error_source": None}, {})
    return sorted(rows, key=lambda c: (c["due"], c["deck"]))


def grade(*, space_id: str, card_id: str, quality: int, today: str,
          path: Optional[Path] = None) -> Dict[str, Any]:
    envelope, space = _space_gate("grade", space_id)
    quality_value = _quality_gate(envelope, quality)
    parsed, _iso = _day_gate("grade", envelope, today)
    with _lock:
        state = load(_NAME, _ENV, "cards", path)
        card = None
        errors: dict[str, BaseException] = {}
        try:
            card = next((c for c in state["cards"]
                         if c.get("id") == card_id
                         and c.get("space_id") == space), None)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["card_probe"] = exc
        verdict = _judge(
            "grade", envelope,
            {"phase": "card_row", "found": card is not None,
             "error_source": "card_probe" if errors else None},
            errors)
        if verdict.get("action") == "refuse_card_missing":
            raise LifeError("卡片不存在于本 Space")
        errors = {}
        facts: dict[str, Any] = {}
        try:
            facts = {
                "reps": _num_fact(card.get("reps", _MISSING), "reps"),
                "interval": _num_fact(
                    card.get("interval_days", _MISSING), "interval_days"),
                "ease": _num_fact(card.get("ease", _MISSING), "ease"),
            }
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["transition_probe"] = exc
            facts = {
                "reps": _num_fact(_MISSING, "reps"),
                "interval": _num_fact(_MISSING, "interval_days"),
                "ease": _num_fact(_MISSING, "ease"),
            }
        verdict = _judge(
            "grade", envelope,
            {"phase": "transition", "quality": quality_value,
             "year": parsed.year, "month": parsed.month,
             "day": parsed.day, **facts,
             "error_source": "transition_probe" if errors else None},
            errors)
        if verdict.get("action") != "graded":
            _raise_transition(verdict)
        card["reps"] = _num_value(verdict["reps"])
        card["interval_days"] = _num_value(verdict["interval"])
        card["ease"] = _num_value(verdict["ease"])
        card["due"] = verdict["due"]
        save(_NAME, _ENV, state, path)
    return dict(card)
