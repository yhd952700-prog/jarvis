"""决策风格 + 关系图（数字孪生面，V3-V10 下一档 D）。

Hughes 2026-12-19 令：推演模拟+决策风格关系图装进 V2，只记
Hughes 允许记的。个人模型唯一权威仍是 ``kernels/memory``——本
模块不造第二真相：全部条目存同一记忆账本单个 key
（``decision-twin:profile``，Space 隔离由记忆核裁定），可查、
可逐条删、可整份清。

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


def add_entry(kind: str, text: str, *, consent: bool = False,
              space_id: Optional[str] = None,
              kernel: Any = None) -> Dict[str, Any]:
    """记一条；无 Hughes 同意（consent=True）拒绝落盘。"""
    if consent is not True:
        raise DecisionTwinError("未获 Hughes 同意，不记录决策风格/关系")
    if kind not in KINDS:
        raise DecisionTwinError(f"未知条目类：{kind!r}（只收 {KINDS}）")
    clean = str(text or "").strip()
    if not clean:
        raise DecisionTwinError("条目内容不能为空")
    if len(clean) > _MAX_TEXT:
        raise DecisionTwinError(f"条目超过 {_MAX_TEXT} 字")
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
    kept = [r for r in rows if r.get("id") != entry_id]
    if len(kept) == len(rows):
        return False
    if kept:
        _save(k, kept, space_id)
    else:
        k.delete_by_key(_KEY, space_id=space_id)
    return True


def clear_entries(*, space_id: Optional[str] = None,
                  kernel: Any = None) -> int:
    k = _kernel(kernel)
    rows = _load(k, space_id)
    if rows:
        k.delete_by_key(_KEY, space_id=space_id)
    return len(rows)


def summary(*, space_id: Optional[str] = None,
            kernel: Any = None) -> Dict[str, Any]:
    rows = list_entries(space_id=space_id, kernel=kernel)
    counts = {kind: 0 for kind in KINDS}
    for r in rows:
        if r.get("kind") in counts:
            counts[r["kind"]] += 1
    return {"total": len(rows), "counts": counts,
            "consent_required": True}
