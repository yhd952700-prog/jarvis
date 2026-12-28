"""决策风格 + 关系图（数字孪生面，V3-V10 下一档 D）。

Hughes 2026-12-19 令：推演模拟+决策风格关系图装进 V2，只记
Hughes 允许记的。个人模型唯一权威仍是 ``kernels/memory``——本
模块不造第二真相：全部条目存同一记忆账本单个 key
（``decision-twin:profile``，Space 隔离由记忆核裁定），可查、
可逐条删、可整份清。

判定唯一权威是双引擎 TS 核心
``sidecar/src/decision-twin.ts``（IPC ``decision.twin``，
第八十八批 A）；本模块只是适配层，不再保留 Python 判定
副本——add 同意门/类别/非空/长度上限顺序、delete 按 id
匹配与删空清键、clear 计数、summary 三类计数全归 TS。
条目文本、条目 id 与关系内容不进 IPC，只有同意布尔、
类别枚举事实、去空白后长度、行类别枚举事实与行 id
匹配布尔进；拒绝文案本地按 reason 回填原文。核心不可用
时调用抛错 fail-closed，绝不回落本地判定记录、删除或
编造汇总。

同意门（fail-closed）：写入必须显式 ``consent=True``（Hughes
本人允许记录），无同意一律拒绝，绝不从对话里偷偷推断落盘。
条目三类：``decision_style`` 决策风格、``relationship`` 关系
（谁重要/什么关系）、``boundary`` 边界（什么事不能碰）。
"""

from __future__ import annotations

import threading
import uuid
from typing import Any, Dict, List, Optional

from ..common.decision_value import decision_verdict_or_none
from ..common.scenario_value import (
    MAX_TWIN_ROWS, count_or_none, kept_indices_or_none,
    space_id_or_none, twin_id_or_none, twin_rows_or_empty,
    twin_text_fact,
)
from ..kernels.memory import MemoryTier, get_memory_kernel

__all__ = ["DecisionTwinError", "KINDS", "add_entry", "list_entries",
           "delete_entry", "clear_entries", "summary", "snapshot"]

# scenario-check-b: load-modify-save under one in-process lock;
# concurrent adds previously kept 1/10 rows (lost update).
_LOCK = threading.RLock()

_KEY = "decision-twin:profile"
KINDS = ("decision_style", "relationship", "boundary")
_MAX_TEXT = 500


class DecisionTwinError(ValueError):
    """决策孪生契约非法（fail-closed）。"""


def _kernel(kernel: Any = None) -> Any:
    if kernel is not None:
        return kernel
    try:
        return get_memory_kernel()
    except Exception:
        # twin-check-c: factory failure echoed raw (secret) text.
        raise DecisionTwinError(
            "决策孪生账本不可用，不读取") from None


def _space(space_id: Any) -> Optional[str]:
    ok, clean = space_id_or_none(space_id)
    if not ok:
        raise DecisionTwinError("space_id 形状非法")
    return clean


def _load(kernel: Any, space_id: Optional[str]) -> List[Dict[str, Any]]:
    try:
        entry = kernel.recall(
            _KEY, tier_filter=[MemoryTier.PERSISTENT],
            space_id=space_id)
        if entry is None:
            return []
        value = entry.value
    except DecisionTwinError:
        raise
    except Exception:
        raise DecisionTwinError(
            "决策孪生账本不可用，不读取") from None
    if type(value) is not list:
        raise DecisionTwinError("决策孪生账本形状非法，不读取")
    return twin_rows_or_empty(value, KINDS)


def _save(kernel: Any, rows: List[Dict[str, Any]],
          space_id: Optional[str]) -> None:
    try:
        kernel.store(_KEY, rows, tier=MemoryTier.PERSISTENT,
                     tags={"decision-twin"}, space_id=space_id)
    except Exception:
        raise DecisionTwinError(
            "决策孪生账本不可用，不记录") from None


def _delete_key(kernel: Any, space_id: Optional[str]) -> None:
    try:
        kernel.delete_by_key(_KEY, space_id=space_id)
    except Exception:
        raise DecisionTwinError(
            "决策孪生账本不可用，不删除") from None


def _judge(method: str, space_id: str | None,
           params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.decision_twin import (
        default_client,
        envelope_space_id,
    )

    return default_client().call(
        method, envelope_space_id(space_id), params)


def add_entry(kind: str, text: str, *, consent: bool = False,
              space_id: Optional[str] = None,
              kernel: Any = None) -> Dict[str, Any]:
    """记一条；无 Hughes 同意（consent=True）拒绝落盘。"""
    from src.dual_engine.decision_twin import kind_fact

    space_id = _space(space_id)
    clean, length_fact = twin_text_fact(text)
    verdict = decision_verdict_or_none(_judge("add", space_id, {
        "consent_is_true": consent is True,
        "kind": kind_fact(kind),
        "clean_length": length_fact,
    }), "add")
    if verdict is None:
        raise DecisionTwinError("决策孪生判定形状非法，不记录")
    if verdict.get("ok") is not True:
        reason = verdict.get("reason")
        if reason == "consent_required":
            raise DecisionTwinError("未获 Hughes 同意，不记录决策风格/关系")
        if reason == "unknown_kind":
            raise DecisionTwinError(f"未知条目类（只收 {KINDS}）")
        if reason == "empty_text":
            raise DecisionTwinError("条目内容不能为空")
        if reason == "text_too_long":
            raise DecisionTwinError(f"条目超过 {_MAX_TEXT} 字")
        raise DecisionTwinError("决策孪生判定拒绝")
    if clean is None:
        raise DecisionTwinError("条目内容须为文字")
    from enum import Enum as _Enum
    kind_value = kind.value if isinstance(kind, _Enum) else kind
    if type(kind_value) is not str or kind_value not in KINDS:
        raise DecisionTwinError("决策孪生判定形状非法，不记录")
    k = _kernel(kernel)
    with _LOCK:
        return _add_locked(k, kind_value, clean, space_id)


def _add_locked(k, kind_value, clean, space_id):
    rows = _load(k, space_id)
    if len(rows) >= MAX_TWIN_ROWS:
        raise DecisionTwinError(f"条目已达上限 {MAX_TWIN_ROWS} 条")
    existing = {r["id"] for r in rows}
    new_id = None
    for _ in range(16):
        candidate = uuid.uuid4().hex[:12]
        if type(candidate) is str and candidate not in existing:
            new_id = candidate
            break
    if new_id is None:
        raise DecisionTwinError("决策孪生条目 id 冲突，不记录")
    row = {"id": new_id, "kind": kind_value, "text": clean}
    rows.append(dict(row))
    _save(k, rows, space_id)
    return row


def list_entries(*, space_id: Optional[str] = None,
                 kernel: Any = None) -> List[Dict[str, Any]]:
    with _LOCK:
        return _load(_kernel(kernel), _space(space_id))


def delete_entry(entry_id: str, *, space_id: Optional[str] = None,
                 kernel: Any = None) -> bool:
    with _LOCK:
        return _delete_locked(entry_id, space_id=space_id,
                              kernel=kernel)


def _delete_locked(entry_id, *, space_id=None, kernel=None):
    space_id = _space(space_id)
    clean_id = twin_id_or_none(entry_id)
    if clean_id is None:
        return False
    k = _kernel(kernel)
    rows = _load(k, space_id)
    verdict = decision_verdict_or_none(_judge("delete", space_id, {
        "rows": [{"id_matches": r.get("id") == clean_id} for r in rows],
    }), "delete")
    expected = [i for i, r in enumerate(rows)
                if r.get("id") != clean_id]
    if verdict is None:
        raise DecisionTwinError("决策孪生判定形状非法，不删除")
    if verdict.get("deleted") is not True:
        if verdict.get("deleted") is False \
                and len(expected) != len(rows):
            raise DecisionTwinError("决策孪生判定形状非法，不删除")
        return False
    indices = kept_indices_or_none(
        verdict.get("kept_indices"), len(rows))
    if indices is None or indices != expected \
            or verdict.get("clear_key") is not (len(expected) == 0):
        raise DecisionTwinError("决策孪生判定形状非法，不删除")
    kept = [rows[i] for i in indices]
    if verdict.get("clear_key") is True:
        _delete_key(k, space_id)
    else:
        _save(k, kept, space_id)
    return True


def clear_entries(*, space_id: Optional[str] = None,
                  kernel: Any = None) -> int:
    with _LOCK:
        return _clear_locked(space_id=space_id, kernel=kernel)


def _clear_locked(*, space_id=None, kernel=None):
    space_id = _space(space_id)
    k = _kernel(kernel)
    rows = _load(k, space_id)
    verdict = decision_verdict_or_none(
        _judge("clear", space_id, {"row_count": len(rows)}), "clear")
    count = count_or_none(verdict.get("count")) if verdict else None
    if verdict is None or count is None or count != len(rows) \
            or verdict.get("clear_key") is not (count > 0):
        raise DecisionTwinError("决策孪生判定形状非法，不清除")
    if verdict.get("clear_key") is True:
        _delete_key(k, space_id)
    return count


def snapshot(*, space_id: Optional[str] = None,
             kernel: Any = None) -> Dict[str, Any]:
    """Summary+entries from one load (no cross-load mismatch)."""
    with _LOCK:
        space = _space(space_id)
        rows = _load(_kernel(kernel), space)
        return {"summary": _summary_rows(rows, space),
                "entries": rows}


def summary(*, space_id: Optional[str] = None,
            kernel: Any = None) -> Dict[str, Any]:
    with _LOCK:
        space = _space(space_id)
        rows = _load(_kernel(kernel), space)
        return _summary_rows(rows, space)


def _summary_rows(rows, space_id) -> Dict[str, Any]:
    from src.dual_engine.decision_twin import (
        DecisionTwinRefusalError,
        kind_fact,
    )

    try:
        verdict = decision_verdict_or_none(_judge("summary", space_id, {
            "rows": [{"kind": kind_fact(r.get("kind"))} for r in rows],
        }), "summary")
    except DecisionTwinRefusalError as exc:
        if exc.reason == "unhashable_kind":
            bad = next(
                (r.get("kind") for r in rows
                 if isinstance(r.get("kind"), (list, dict))), None)
            raise TypeError(
                f"unhashable type: '{type(bad).__name__}'") from exc
        raise
    if verdict is None:
        raise DecisionTwinError("决策孪生判定形状非法")
    total = count_or_none(verdict.get("total"))
    raw_counts = verdict.get("counts")
    if total is None or not isinstance(raw_counts, dict) \
            or not isinstance(verdict.get("consent_required"), bool):
        raise DecisionTwinError("决策孪生判定形状非法")
    counts = {}
    for kind in KINDS:
        number = count_or_none(raw_counts.get(kind, 0))
        if number is None:
            raise DecisionTwinError("决策孪生判定形状非法")
        counts[kind] = number
    if total != len(rows) or sum(counts.values()) != total \
            or verdict.get("consent_required") is not True:
        raise DecisionTwinError("决策孪生判定形状非法")
    return {
        "total": total,
        "counts": counts,
        "consent_required": verdict.get("consent_required") is True,
    }
