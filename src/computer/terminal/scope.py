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
        from src.common.terminal_value import (
            optional_terminal_id, terminal_id_or_none)

        space = terminal_id_or_none(self.space_id)
        bot = optional_terminal_id(self.bot_key)
        session = optional_terminal_id(self.session_id)
        if space is None:
            raise ScopeError("space_required: terminal action has no space_id")
        if bot is None or session is None:
            raise ScopeError("terminal scope identity invalid")
        object.__setattr__(self, "space_id", space)
        object.__setattr__(self, "bot_key", bot)
        object.__setattr__(self, "session_id", session)


_current: ContextVar = ContextVar("jarvis_terminal_scope", default=None)


def _shape_ok(scope: object) -> bool:
    # scope-check-b: evil subclass property / tampered fields
    # fail-closed instead of crashing the gate.
    if not isinstance(scope, TerminalScope):
        return False
    try:
        from src.common.terminal_value import (
            optional_terminal_id, terminal_id_or_none)

        return (
            terminal_id_or_none(scope.space_id) == scope.space_id
            and optional_terminal_id(scope.bot_key) == scope.bot_key
            and optional_terminal_id(scope.session_id) == scope.session_id
        )
    except Exception:  # noqa: BLE001
        return False


def current_scope() -> Optional[TerminalScope]:
    scope = _current.get()
    return scope if _shape_ok(scope) else None


@contextmanager
def bind_scope(scope: TerminalScope) -> Iterator[TerminalScope]:
    if not _shape_ok(scope):
        raise ScopeError("terminal scope invalid")
    if _current.get() is not None and current_scope() is None:
        # scope-check-c: tampered bound scope reads unbound, but
        # binding another Space inside it must not slip refusal.
        raise ScopeError("terminal scope invalid: bound scope tampered")
    existing = current_scope()
    if existing is not None and existing.space_id != scope.space_id:
        raise ScopeError(
            f"cross_space: bound to {existing.space_id}, "
            f"refusing {scope.space_id}")
    if existing is not None and (
            (existing.bot_key and scope.bot_key != existing.bot_key)
            or (existing.session_id
                and scope.session_id != existing.session_id)):
        # scope-check-c: nested bind keeps the bound bot/session
        # identity; switching bot mid-activity borrows its terminal.
        raise ScopeError(
            "cross_bot: bound terminal identity cannot switch nested")
    token = _current.set(scope)
    try:
        yield scope
    finally:
        _current.reset(token)


def require_scope(space_id: str) -> TerminalScope:
    """校验当前绑定与动作 space 一致；未绑定/不一致 fail-closed。"""
    scope = current_scope()
    if scope is None:
        raise ScopeError("space_required: no terminal scope bound")
    from src.common.terminal_value import terminal_id_or_none

    if terminal_id_or_none(space_id) != scope.space_id:
        # scope-check: garbage action space never repr-rides error.
        raise ScopeError(
            f"cross_space: action space != bound {scope.space_id}")
    return scope
