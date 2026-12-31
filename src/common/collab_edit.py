"""实时协作编辑判定层（TS 核心判定）。

判定唯一权威是 TS 核心
``sidecar/src/collab-edit-judgement.ts``
（双引擎 220A 真移植，判定形态 Paperclip MIT
validators，IPC ``collab.edit``）：版本向量
形状/条目门与 equal/ahead/behind/concurrent
因果判定、在场 space 门/同 Space 选取（他
Space 只计数不回显身份）/last_seen 数值门/
ttl 过期判定。此前 Python 判定已删，本模块
只做分阶段探针适配保旧序短路：向量 a 检查、
向量 b 检查、按旧 set 序逐对大于判定、space
真值、逐 peer 在场判定。typed facts 进 IPC
（探针结果、精确数值事实），actor/space 原文
不进 IPC，online 的 actor/last_seen 本地按
索引回填。compare 信封走 global_legacy，
presence 走其 Space（非空白 str 时）。核心
不可用上抛 fail-closed，绝不本地编造因果/
在场判定；并发只报告，绝不静默覆盖。冷路径
（tech cluster collab/check 路由）。

怪癖保：bool 计数拒绝、falsy actor 拒绝、缺失
actor 按 0 计、非数值/bool last_seen 计过期、
NaN 比较恒 False 计过期、过期为
``now - last <= ttl`` CPython int/float 算术
（精确 int 路径、double 路径巨大 int 溢出
OverflowError）；探针错误只在旧判定抛出处按
旧序抛。数值子类重写与 now/ttl/last 的非
int/float 数值类型（Decimal/Fraction/complex）
不 honoured（精确存储值，capacity-budget
模式登记收窄）。
"""
from __future__ import annotations

import math
from typing import Any

__all__ = ["compare_version_vectors", "presence_status"]

_ERROR_TEXT = {
    "vector_dict": "version vector must be dict",
    "vector_entries": "version vector entries must be actor->int>=0",
    "space_required": "space_id required",
}


def _judge(method: str, envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.collab_edit_judgement import judge

    verdict = judge(method, envelope, params)
    action = verdict.get("action")
    if action == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        if source == "gt_type":
            raise TypeError(
                "'>' not supported between instances of "
                f"'{verdict.get('left_type')}' and "
                f"'{verdict.get('right_type')}'")
        if source == "sub_type":
            raise TypeError(
                "unsupported operand type(s) for -: "
                f"'{verdict.get('left_type')}' and "
                f"'{verdict.get('right_type')}'")
        if source == "le_type":
            raise TypeError(
                "'<=' not supported between instances of "
                f"'{verdict.get('left_type')}' and "
                f"'{verdict.get('right_type')}'")
        if source == "sub_overflow":
            raise OverflowError("int too large to convert to float")
        raise TypeError(
            f"collab edit probe {source} failed "
            "without a captured error")
    if action == "error":
        raise ValueError(_ERROR_TEXT[str(verdict.get("code"))])
    return verdict


def _fact(value: Any) -> dict[str, Any]:
    """Typed numeric fact from the exact stored value
    (unbound as_integer_ratio); overridden
    __int__/__float__/rich-comparison on a numeric
    subclass is not honoured -- registered narrowing,
    the legacy comparisons read the stored value
    absent such overrides."""
    if value is None:
        return {"kind": "none", "cls": None, "num": None,
                "den": None, "value": None, "type_name": "NoneType"}
    if isinstance(value, bool):
        return {"kind": "bool", "cls": "finite",
                "num": str(int.__int__(value)), "den": "1",
                "value": None, "type_name": "bool"}
    if isinstance(value, int):
        num, den = int.as_integer_ratio(value)
        return {"kind": "int", "cls": "finite", "num": str(num),
                "den": str(den), "value": None, "type_name": "int"}
    if isinstance(value, float):
        if math.isnan(value):
            cls = "nan"
        elif math.isinf(value):
            cls = "inf" if value > 0 else "-inf"
        else:
            num, den = float.as_integer_ratio(value)
            return {"kind": "float", "cls": "finite", "num": str(num),
                    "den": str(den), "value": float.__repr__(value),
                    "type_name": "float"}
        return {"kind": "float", "cls": cls, "num": None, "den": None,
                "value": float.__repr__(value), "type_name": "float"}
    return {"kind": "other", "cls": None, "num": None, "den": None,
            "value": None, "type_name": type(value).__name__}


def _check_vector(vec: Any, envelope: str) -> None:
    errors: dict[str, BaseException] = {}
    entries: list[dict[str, Any]] = []
    is_dict = isinstance(vec, dict)
    if is_dict:
        try:
            iterator = iter(vec.items())
            while True:
                try:
                    entry = next(iterator)
                except StopIteration:
                    break
                actor, count = entry
                actor_truthy = bool(actor)
                if not actor_truthy:
                    entries.append({
                        "actor_truthy": False,
                        "count_kind": "other",
                        "count_negative": None})
                    break
                if isinstance(count, bool):
                    kind, negative = "bool", None
                elif isinstance(count, int):
                    kind = "int"
                    negative = int.__int__(count) < 0
                else:
                    kind, negative = "other", None
                entries.append({
                    "actor_truthy": True, "count_kind": kind,
                    "count_negative": negative})
                # Legacy raises at the first terminal entry;
                # later entries are never probed.
                if kind != "int" or negative:
                    break
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["check_probe"] = exc
    _judge("compare_version_vectors", envelope, {
        "phase": "check", "is_dict": is_dict, "entries": entries,
        "error_source": "check_probe" if errors else None}, errors)


def compare_version_vectors(a: dict, b: dict) -> str:
    """返回 equal/ahead/behind/concurrent（a 相对 b）。"""
    from src.dual_engine.collab_edit_judgement import GLOBAL_SPACE

    _check_vector(a, GLOBAL_SPACE)
    _check_vector(b, GLOBAL_SPACE)
    errors: dict[str, BaseException] = {}
    actors: set = set()
    try:
        actors = set(a) | set(b)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["actors_probe"] = exc
    if errors:
        _judge("compare_version_vectors", GLOBAL_SPACE, {
            "phase": "relation", "a_gt": False, "b_gt": False,
            "error_source": "actors_probe"}, errors)
    gt: dict[str, bool] = {}
    for direction in ("a", "b"):
        found = False
        for actor in actors:
            errors = {}
            a_value = b_value = None
            try:
                if direction == "a":
                    a_value = a.get(actor, 0)
                    b_value = b.get(actor, 0)
                else:
                    b_value = b.get(actor, 0)
                    a_value = a.get(actor, 0)
            except BaseException as exc:  # noqa: BLE001 - TS selects
                errors["pair_probe"] = exc
            verdict = _judge("compare_version_vectors", GLOBAL_SPACE, {
                "phase": "pair", "direction": direction,
                "a": _fact(a_value), "b": _fact(b_value),
                "error_source": "pair_probe" if errors else None},
                errors)
            if verdict.get("gt") is True:
                found = True
                break
        gt[direction] = found
    verdict = _judge("compare_version_vectors", GLOBAL_SPACE, {
        "phase": "relation", "a_gt": gt["a"], "b_gt": gt["b"],
        "error_source": None}, {})
    return str(verdict.get("relation"))


def presence_status(peers: list[dict], *, space_id: str, now: float,
                    ttl_seconds: float) -> dict:
    """同 Space 在场判定；他 Space 只计数不回显身份。"""
    from src.dual_engine.collab_edit_judgement import GLOBAL_SPACE

    envelope = (str.__str__(space_id)
                if isinstance(space_id, str) and space_id.strip()
                else GLOBAL_SPACE)
    errors: dict[str, BaseException] = {}
    space_truthy: bool | None = None
    try:
        space_truthy = bool(space_id)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["space_probe"] = exc
    _judge("presence_status", envelope, {
        "phase": "space", "space_truthy": space_truthy,
        "error_source": "space_probe" if errors else None}, errors)

    verdicts: list[str] = []
    online_values: dict[int, tuple[Any, Any]] = {}
    peer_list: list[Any] = []
    iteration_error: BaseException | None = None
    try:
        iterator = iter(peers)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        iterator = None
        iteration_error = exc
    while iterator is not None:
        try:
            peer = next(iterator)
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001 - TS selects
            iteration_error = exc
            break
        peer_list.append(peer)
        errors = {}
        match: bool | None = None
        last: Any = None
        stage = "peer_probe"
        try:
            match = not bool(peer.get("space_id") != space_id)
            if match:
                stage = "last_probe"
                last = peer.get("last_seen_utc")
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors[stage] = exc
        params: dict[str, Any] = {
            "phase": "peer", "match": match,
            "error_source": next(iter(errors), None)}
        if match and not errors:
            params["last"] = _fact(last)
            params["now"] = _fact(now)
            params["ttl"] = _fact(ttl_seconds)
        verdict = _judge("presence_status", envelope, params, errors)
        peer_verdict = str(verdict.get("verdict"))
        verdicts.append(peer_verdict)
        if peer_verdict == "online":
            errors = {}
            actor: Any = None
            try:
                actor = peer.get("actor")
            except BaseException as exc:  # noqa: BLE001 - TS selects
                errors["actor_probe"] = exc
            if errors:
                _judge("presence_status", envelope, {
                    "phase": "final", "verdicts": verdicts,
                    "error_source": "actor_probe"}, errors)
            online_values[len(peer_list) - 1] = (actor, last)
    if iteration_error is not None:
        _judge("presence_status", envelope, {
            "phase": "final", "verdicts": verdicts,
            "error_source": "peers_probe"},
            {"peers_probe": iteration_error})
    verdict = _judge("presence_status", envelope, {
        "phase": "final", "verdicts": verdicts,
        "error_source": None}, {})
    online = [{"actor": online_values[int(i)][0],
               "last_seen_utc": online_values[int(i)][1]}
              for i in verdict.get("online_indices") or []]
    return {"online": online,
            "expired": int(verdict.get("expired") or 0),
            "other_space": int(verdict.get("other_space") or 0)}
