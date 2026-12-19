"""Terminal 作用域（适配 Hermes terminal_scope / teardown_scope）。

动作必须带 SpaceContext：TerminalScope(space_id, bot_key, session_id)
在执行全程绑定（contextvar），缺 space_id fail-closed；嵌套绑定到
别的 Space 直接拒绝（跨 Space 不借道），同 Space 可重入。
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Iterator, Optional


class ScopeError(PermissionError):
    pass


@dataclass(frozen=True)
class TerminalScope:
    space_id: str
    bot_key: str = ""
    session_id: str = ""

    def __post_init__(self):
        if not str(self.space_id or "").strip():
            raise ScopeError("space_required: terminal action has no space_id")


_current: ContextVar = ContextVar("jarvis_terminal_scope", default=None)


def current_scope() -> Optional[TerminalScope]:
    return _current.get()


@contextmanager
def bind_scope(scope: TerminalScope) -> Iterator[TerminalScope]:
    existing = _current.get()
    if existing is not None and existing.space_id != scope.space_id:
        raise ScopeError(
            f"cross_space: bound to {existing.space_id}, "
            f"refusing {scope.space_id}")
    token = _current.set(scope)
    try:
        yield scope
    finally:
        _current.reset(token)


def require_scope(space_id: str) -> TerminalScope:
    """校验当前绑定与动作 space 一致；未绑定/不一致 fail-closed。"""
    scope = _current.get()
    if scope is None:
        raise ScopeError("space_required: no terminal scope bound")
    if str(space_id or "").strip() != scope.space_id:
        raise ScopeError(
            f"cross_space: action space {space_id!r} != bound {scope.space_id!r}")
    return scope
