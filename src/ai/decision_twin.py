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

import uuid
from typing import Any, Dict, List, Optional

from ..kernels.memory import MemoryTier, get_memory_kernel

__all__ = ["DecisionTwinError", "KINDS", "add_entry", "list_entries",
           "delete_entry", "clear_entries", "summary"]

_KEY = "decision-twin:profile"
KINDS = ("decision_style", "relationship", "boundary")
_MAX_TEXT = 500


class DecisionTwinError(ValueError):
    """决策孪生契约非法（fail-closed）。"""


def _kernel(kernel: Any = None) -> Any:
    return kernel if kernel is not None else get_memory_kernel()


def _load(kernel: Any, space_id: Optional[str]) -> List[Dict[str, Any]]:
    entry = kernel.recall(
        _KEY, tier_filter=[MemoryTier.PERSISTENT], space_id=space_id)
    if entry is None or not isinstance(entry.value, list):
        return []
    return [dict(e) for e in entry.value if isinstance(e, dict)]


def _save(kernel: Any, rows: List[Dict[str, Any]],
          space_id: Optional[str]) -> None:
    kernel.store(_KEY, rows, tier=MemoryTier.PERSISTENT,
                 tags={"decision-twin"}, space_id=space_id)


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

    clean = str(text or "").strip()
    verdict = _judge("add", space_id, {
        "consent_is_true": consent is True,
        "kind": kind_fact(kind),
        "clean_length": len(clean),
    })
    if not verdict.get("ok"):
        reason = verdict.get("reason")
        if reason == "consent_required":
            raise DecisionTwinError("未获 Hughes 同意，不记录决策风格/关系")
        if reason == "unknown_kind":
            raise DecisionTwinError(f"未知条目类：{kind!r}（只收 {KINDS}）")
        if reason == "empty_text":
            raise DecisionTwinError("条目内容不能为空")
        if reason == "text_too_long":
            raise DecisionTwinError(f"条目超过 {_MAX_TEXT} 字")
        raise DecisionTwinError(f"决策孪生判定拒绝：{reason}")
    k = _kernel(kernel)
    rows = _load(k, space_id)
    row = {"id": uuid.uuid4().hex[:12], "kind": kind, "text": clean}
    rows.append(row)
    _save(k, rows, space_id)
    return row


def list_entries(*, space_id: Optional[str] = None,
                 kernel: Any = None) -> List[Dict[str, Any]]:
    return _load(_kernel(kernel), space_id)


def delete_entry(entry_id: str, *, space_id: Optional[str] = None,
                 kernel: Any = None) -> bool:
    k = _kernel(kernel)
    rows = _load(k, space_id)
    verdict = _judge("delete", space_id, {
        "rows": [{"id_matches": r.get("id") == entry_id} for r in rows],
    })
    if not verdict.get("deleted"):
        return False
    kept = [rows[i] for i in verdict.get("kept_indices") or []]
    if verdict.get("clear_key"):
        k.delete_by_key(_KEY, space_id=space_id)
    else:
        _save(k, kept, space_id)
    return True


def clear_entries(*, space_id: Optional[str] = None,
                  kernel: Any = None) -> int:
    k = _kernel(kernel)
    rows = _load(k, space_id)
    verdict = _judge("clear", space_id, {"row_count": len(rows)})
    if verdict.get("clear_key"):
        k.delete_by_key(_KEY, space_id=space_id)
    return int(verdict.get("count") or 0)


def summary(*, space_id: Optional[str] = None,
            kernel: Any = None) -> Dict[str, Any]:
    from src.dual_engine.decision_twin import (
        DecisionTwinRefusalError,
        kind_fact,
    )

    rows = list_entries(space_id=space_id, kernel=kernel)
    try:
        verdict = _judge("summary", space_id, {
            "rows": [{"kind": kind_fact(r.get("kind"))} for r in rows],
        })
    except DecisionTwinRefusalError as exc:
        if exc.reason == "unhashable_kind":
            bad = next(
                (r.get("kind") for r in rows
                 if isinstance(r.get("kind"), (list, dict))), None)
            raise TypeError(
                f"unhashable type: '{type(bad).__name__}'") from exc
        raise
    return {
        "total": int(verdict.get("total") or 0),
        "counts": {
            kind: int((verdict.get("counts") or {}).get(kind) or 0)
            for kind in KINDS
        },
        "consent_required": bool(verdict.get("consent_required")),
    }
