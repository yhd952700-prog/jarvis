"""Runtime scope core: which Space, agent and actor the current activity serves.

Ported from Hermes Agent (Nous Research) ``hermes_scope.py`` at commit
f475d8c, MIT License (Copyright (c) 2025 Nous Research). Adaptations:
upstream ``tenant`` is JARVIS ``space`` (one company = one Space;
``GLOBAL_SPACE`` = the ``global_legacy`` bucket for unscoped legacy work),
``is_local`` is ``is_global``, the profile-home/secret/terminal state fields
are dropped (secrets stay in the JARVIS vault), and the JARVIS Space layer
(``bind_space_scope`` / ``approval_floor_block``) is appended below. The
value types, context-local slot, push/pop/replay and ``carry`` machinery are
the upstream core unchanged in behaviour.

Every runtime activity binds a :class:`Scope`: a goal run, a resident-pump
item, a turn. A turn binds a :class:`TurnScope`, which adds the session, the
turn and the turn's :class:`Fence` (session interface only -- session
store/persistence belongs to the Session shard, not this module). The actor
is always present: the person the activity serves, or a :class:`System`
reason for work no person started. A non-global Space scope must name its
owner and whether the activity may administer the agent; runtime activities
default to ``can_administer=False`` (fail-closed).
"""

from __future__ import annotations

import weakref
from contextlib import contextmanager
from contextvars import ContextVar, copy_context
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Iterator, NamedTuple, Optional, ParamSpec, TypeVar, cast

from src.common.session_value import (
    fence_counter_or_none,
    scope_id_or_none,
    scope_reason_or_none,
    session_principal_or_none,
)

from .runtime_self_protection import command_deletes_runtime

_P = ParamSpec("_P")
_R = TypeVar("_R")

GLOBAL_SPACE = "global_legacy"


@dataclass(frozen=True)
class Principal:
    """A person: the member of a space an activity acts for."""

    id: str

    def __post_init__(self) -> None:
        # session-check-d: canonical principal judgement (blank /
        # newline / huge / role: reserved never bind a session).
        canonical = session_principal_or_none(self.id)
        if canonical is None:
            raise ValueError("Principal.id is not a valid principal")
        object.__setattr__(self, "id", canonical)


@dataclass(frozen=True)
class System:
    """Work no person started (boot probes, config reloads): names why it runs."""

    reason: str

    def __post_init__(self) -> None:
        reason = scope_reason_or_none(self.reason)
        if reason is None:
            raise ValueError("System.reason is not a valid reason")
        object.__setattr__(self, "reason", reason)


@dataclass(frozen=True)
class Group:
    """A set of a space's principals that owns shared agents. Membership lives with the identity
    provider, not here: a scope carries only what the signed claim granted."""

    id: str

    def __post_init__(self) -> None:
        group_id = scope_id_or_none(self.id)
        if group_id is None:
            raise ValueError("Group.id is not a valid group id")
        object.__setattr__(self, "id", group_id)


Actor = Principal | System
Owner = Principal | Group

# The single user of a local install. Local installs have one person, so every local activity
# acts for them; a shared deployment resolves the actor from the signed inbound frame instead.
LOCAL_OWNER = Principal("owner")


def _positive_int(value: object, what: str) -> None:
    if fence_counter_or_none(value) is None:
        raise ValueError(f"{what} must be a positive bounded int")


@dataclass(frozen=True)
class Fence:
    """The lease a turn runs under: the owner epoch of the replica that claimed it and the
    session's runtime generation at the claim. A store checks it against the session's current
    lease on every write the turn makes, so a superseded owner's late write is rejected."""

    epoch: int
    generation: int

    def __post_init__(self) -> None:
        _positive_int(self.epoch, "Fence.epoch")
        _positive_int(self.generation, "Fence.generation")


_UNSET_OWNER: Owner = cast(Owner, None)
_UNSET_ADMIN: bool = cast(bool, None)


@dataclass(frozen=True)
class Scope:
    """Who an activity serves: ``(space, agent, actor)``, plus the agent's owner and whether the
    activity may administer the agent (its keys, settings, plugins, cron, deletion). Any turn,
    administering or not, still updates the agent's memory and skills.

    ``owner`` and ``can_administer`` are keyword-only. A local scope may omit them: the owner is
    the local person (the actor when it is a person, else :data:`LOCAL_OWNER`) and it may
    administer. A hosted scope must name both, as its identity verifier read them from a signed
    claim; who administers is decided by the JARVIS Space authority, never here."""

    space: str
    agent: str
    actor: Actor
    owner: Owner = field(default=_UNSET_OWNER, kw_only=True)
    can_administer: bool = field(default=_UNSET_ADMIN, kw_only=True)

    def __post_init__(self) -> None:
        space = scope_id_or_none(self.space, allow_global_legacy=True)
        if space is None:
            raise ValueError("Scope.space is not a valid space id")
        object.__setattr__(self, "space", space)
        agent = scope_id_or_none(self.agent)
        if agent is None:
            raise ValueError("Scope.agent is not a valid agent id")
        object.__setattr__(self, "agent", agent)
        if not isinstance(self.actor, (Principal, System)):
            raise TypeError("Scope.actor must be a Principal or a System")
        if self.owner is None or self.can_administer is None:
            if not self.is_global:
                raise ValueError("a Space Scope must name its owner and whether it may administer")
            if self.owner is None:
                object.__setattr__(self, "owner", self.actor if isinstance(self.actor, Principal) else LOCAL_OWNER)
            if self.can_administer is None:
                object.__setattr__(self, "can_administer", True)
        if not isinstance(self.owner, (Principal, Group)):
            raise TypeError("Scope.owner must be a Principal or a Group")
        if type(self.can_administer) is not bool:
            raise TypeError("Scope.can_administer must be a bool")

    @property
    def is_global(self) -> bool:
        return self.space == GLOBAL_SPACE

    def for_turn(self, session: str, turn: str, fence: Fence) -> TurnScope:
        """This scope as one turn of *session*, run under *fence*."""
        return TurnScope(self.space, self.agent, self.actor, session, turn, fence,
                         owner=self.owner, can_administer=self.can_administer)


@dataclass(frozen=True)
class TurnScope(Scope):
    """A :class:`Scope` for one turn: adds the session the turn belongs to, the turn id and the
    :class:`Fence` it was claimed under."""

    session: str
    turn: str
    fence: Fence

    def __post_init__(self) -> None:
        Scope.__post_init__(self)
        session = scope_id_or_none(self.session, 512)
        if session is None:
            raise ValueError("TurnScope.session is not a valid session id")
        object.__setattr__(self, "session", session)
        turn = scope_id_or_none(self.turn, 512)
        if turn is None:
            raise ValueError("TurnScope.turn is not a valid turn id")
        object.__setattr__(self, "turn", turn)
        if not isinstance(self.fence, Fence):
            raise TypeError("TurnScope.fence must be a Fence")

    def for_turn(self, session: str, turn: str, fence: Fence) -> TurnScope:
        return replace(self, session=session, turn=turn, fence=fence)


class ScopeSwitchRefused(RuntimeError):
    """A change that would split the bound scope, or move a hosted one.

    A hosted activity's agent comes from the signed inbound frame; switching to another profile
    mid-activity would serve one agent's work with another's state. Inside any bound scope,
    moving to another Space mid-activity would serve one Space's work with
    another's state. Bind a new scope at the activity's entry point instead
    (``bind_space_scope``)."""


@dataclass(frozen=True)
class ScopeState:
    """The bound runtime scope as one immutable value (``None``: unscoped).

    JARVIS adaptation: upstream also carried profile home / secret mapping /
    terminal policy in this state; JARVIS keeps secrets in the vault and has
    no profile-home concept, so the state is the scope alone. The
    push/pop/replay machinery below is unchanged.
    """

    scope: Scope | None = None

    def __post_init__(self) -> None:
        if self.scope is not None and not isinstance(self.scope, Scope):
            raise TypeError("ScopeState.scope must be a Scope or None")
        # scope-check: tampered-field Scope rejected at construction;
        # _scope_shape_ok defined below, resolved at call time.
        if self.scope is not None and not _scope_shape_ok(self.scope):
            raise TypeError("ScopeState.scope must be a Scope or None")


_EMPTY = ScopeState()


def _scope_shape_ok(scope: object) -> bool:
    """scope-check: post-construction tampered Scope fail-closed.

    Frozen dataclasses can be object.__setattr__-tampered; readers
    must not return a container space (secret repr) or a truthy
    "false" can_administer. Judgement delegates session_value.
    """
    if not isinstance(scope, Scope):
        return False
    try:
        return _scope_shape_judged(scope)
    except Exception:  # noqa: BLE001 - evil property fail-closed
        return False


def _scope_shape_judged(scope: Scope) -> bool:
    if scope_id_or_none(scope.space, allow_global_legacy=True) != scope.space:
        return False
    if scope_id_or_none(scope.agent) != scope.agent:
        return False
    actor = scope.actor
    if isinstance(actor, Principal):
        if session_principal_or_none(actor.id) != actor.id:
            return False
    elif isinstance(actor, System):
        if scope_reason_or_none(actor.reason) != actor.reason:
            return False
    else:
        return False
    owner = scope.owner
    if isinstance(owner, Principal):
        if session_principal_or_none(owner.id) != owner.id:
            return False
    elif isinstance(owner, Group):
        if scope_id_or_none(owner.id) != owner.id:
            return False
    else:
        return False
    if type(scope.can_administer) is not bool:
        return False
    if isinstance(scope, TurnScope):
        if scope_id_or_none(scope.session, 512) != scope.session:
            return False
        if scope_id_or_none(scope.turn, 512) != scope.turn:
            return False
        fence = scope.fence
        if not isinstance(fence, Fence):
            return False
        if fence_counter_or_none(fence.epoch) is None:
            return False
        if fence_counter_or_none(fence.generation) is None:
            return False
    return True


class _Change:
    """One :func:`push_state`: the fields it set, the scope it was made in (its owner), and a weak
    reference to its token. A change whose token is gone can never be reset, so it is permanent."""

    __slots__ = ("fields", "owner", "token")

    def __init__(self, fields: dict[str, Any], owner: Scope | None) -> None:
        self.fields, self.owner = fields, owner
        self.token: Callable[[], StateToken | None] = lambda: None

    def resettable(self) -> bool:
        return self.token() is not None


class _Node(NamedTuple):
    state: ScopeState
    change: _Change
    parent: _Node | None


_STATE: ContextVar[_Node | None] = ContextVar("jarvis_runtime_scope_state", default=None)


def current_state() -> ScopeState:
    node = _STATE.get()
    if node is None:
        return _EMPTY
    try:
        state = node.state
    except Exception:  # noqa: BLE001 - tampered node fail-closed
        return _EMPTY
    # scope-check: tampered state/scope reads unscoped fail-closed.
    if not isinstance(state, ScopeState):
        return _EMPTY
    if state.scope is not None and not _scope_shape_ok(state.scope):
        return _EMPTY
    return state


def current_scope() -> Scope | None:
    """The bound scope, or ``None`` outside any scoped activity."""
    return current_state().scope


class StateToken:
    """Undoes one :func:`push_state`; usable as a context manager. Resetting twice, or after the
    change was already removed (its owning scope was reset), does nothing."""

    __slots__ = ("__weakref__", "_change")

    def __init__(self, change: _Change) -> None:
        self._change = change
        change.token = weakref.ref(self)

    def reset(self) -> None:
        pop_state(self)

    def __enter__(self) -> StateToken:
        return self

    def __exit__(self, *_exc: object) -> None:
        pop_state(self)


def _fold(node: _Node | None) -> _Node | None:
    """Merge every run of adjacent changes that can no longer be reset and share an owner into one
    change. Such changes are permanent and replay together, so a caller that discards its tokens
    (a set with no reset, or one token variable reassigned in a loop) keeps the chain as long as
    the number of live tokens, not the number of calls. Returns *node* itself when nothing folds."""
    chain: list[_Node] = []
    while node is not None:
        chain.append(node)
        node = node.parent
    rebuilt: _Node | None = None
    folded = False
    for current in reversed(chain):
        below = rebuilt
        if (below is not None and not current.change.resettable() and not below.change.resettable()
                and current.change.owner is below.change.owner):
            merged = _Change({**below.change.fields, **current.change.fields}, current.change.owner)
            rebuilt, folded = _Node(current.state, merged, below.parent), True
        else:
            rebuilt = current if not folded else _Node(current.state, current.change, below)
    return rebuilt


def push_state(**fields: Any) -> StateToken:
    """Install the current state with *fields* (of :class:`ScopeState`) changed."""
    if set(fields) - {"scope"}:
        raise ValueError("push_state fields are not valid state fields")
    if "scope" in fields and fields["scope"] is not None \
            and not _scope_shape_ok(fields["scope"]):
        raise TypeError("push_state scope must be a Scope or None")
    node = _fold(_STATE.get())
    state = node.state if node is not None else _EMPTY
    change = _Change(fields, state.scope)
    token = StateToken(change)
    _STATE.set(_Node(replace(state, **fields), change, node))
    return token


def _agent(scope: Scope | None) -> tuple[str, str] | None:
    return None if scope is None else (scope.space, scope.agent)


def pop_state(token: StateToken) -> None:
    """Remove *token*'s change from this context's state.

    The changes made after it are replayed in order, except those made inside a scope the
    replayed state no longer has: state pushed inside a scope goes with that scope. So the result
    is always a state some sequence of whole binds could have produced, never one piece of a
    profile next to another profile's. Leaving a Space agent is refused unless *token* is the
    bind that entered it."""
    if not isinstance(token, StateToken):
        raise TypeError("pop_state token must be a StateToken")
    node, later = _STATE.get(), []
    while node is not None and node.change is not token._change:
        later.append(node.change)
        node = node.parent
    if node is None:
        return
    before = current_state()
    rebuilt = node.parent
    for change in reversed(later):
        state = rebuilt.state if rebuilt is not None else _EMPTY
        if state.scope is change.owner:
            rebuilt = _Node(replace(state, **change.fields), change, rebuilt)
    after = rebuilt.state if rebuilt is not None else _EMPTY
    if before.scope is not None and not before.scope.is_global and _agent(after.scope) != _agent(before.scope):
        base = node.parent.state if node.parent is not None else _EMPTY
        entered = _agent(token._change.fields.get("scope")) == _agent(before.scope) != _agent(base.scope)
        if not entered:
            raise ScopeSwitchRefused(
                "a reset would leave the bound Space agent from inside "
                "it; only the bind that entered it can")
    _STATE.set(rebuilt)


def carry(fn: Callable[_P, _R]) -> Callable[_P, _R]:
    """Wrap *fn* to run in a fresh copy of the caller's ``contextvars`` context.

    Threads and executor workers do not inherit the caller's bound :class:`ScopeState`; wrapping a
    target or callback with ``carry(fn)`` preserves the bound scope across thread hops and stays safe to invoke repeatedly.
    """
    captured = copy_context()

    def _run(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        return captured.copy().run(fn, *args, **kwargs)

    return _run


# ---------------------------------------------------------------------------
# JARVIS Space / approval layer (added on the ported Hermes core)
# ---------------------------------------------------------------------------

def _audit_bind(space: str, agent_id: str, outcome: str, reason: str) -> None:
    """Capability-layer audit for scope binds (replaces the deleted
    runtime_loop step audit); fail-loud-not-fatal via src.ai.audit.emit."""
    try:
        from .audit import emit

        emit("p3.runtime_scope.bind", module="src.ai.runtime_scope",
             outcome=outcome, reason=reason, space_id=space, agent_id=agent_id)
    except Exception:  # noqa: BLE001 - audit must never break binding
        pass


@contextmanager
def bind_space_scope(
    space_id: str = "",
    *,
    agent_id: str = "jarvis",
    actor_id: Optional[str] = None,
    owner_id: Optional[str] = None,
    can_administer: bool | None = None,
    system_reason: str = "runtime activity",
) -> Iterator[Scope]:
    """Bind the runtime scope for one activity; refuse cross-Space rebinds.

    Empty *space_id* binds the ``global_legacy`` bucket. Inside a bound
    scope, binding a different Space (including global) raises
    :class:`ScopeSwitchRefused` -- one activity never serves two Spaces.
    Nested binds of the same Space (a turn inside a goal run) are allowed.
    """
    # 主人判定（owner-check 2026-12-26）：can_administer 只认真
    # bool（"false" 字符串此前 bool() 化授予管理权）；actor/owner
    # 走 owner_value 规范化，空白/保留名拒绝，不造影子主人。
    if can_administer is not None and type(can_administer) is not bool:
        raise ValueError("can_administer must be a bool")
    from src.common.owner_value import owner_principal_or_none
    actor_canonical = (owner_principal_or_none(actor_id)
                       if actor_id is not None else None)
    if actor_id is not None and actor_canonical is None:
        raise ValueError("actor_id is not a valid principal")
    owner_canonical = (owner_principal_or_none(owner_id)
                       if owner_id is not None else None)
    if owner_id is not None and owner_canonical is None:
        raise ValueError("owner_id is not a valid principal")
    # session-check-d: container space previously str()-ified into
    # a repr Space ("['SECRET']"); huge/newline ids rode audit.
    if space_id is None or (isinstance(space_id, str)
                            and not space_id.strip()):
        space = GLOBAL_SPACE
    else:
        judged_space = scope_id_or_none(space_id, allow_global_legacy=True)
        if judged_space is None:
            raise ValueError("space_id is not a valid space id")
        space = judged_space
    if agent_id is None or (isinstance(agent_id, str)
                            and not agent_id.strip()):
        agent = "jarvis"
    else:
        judged_agent = scope_id_or_none(agent_id)
        if judged_agent is None:
            raise ValueError("agent_id is not a valid agent id")
        agent = judged_agent
    if scope_reason_or_none(system_reason) is None:
        raise ValueError("system_reason is not a valid reason")
    current = current_scope()
    if current is None and _STATE.get() is not None \
            and _STATE.get().state.scope is not None:
        # scope-check-c: a tampered bound scope reads unscoped, but
        # binding another Space inside it must not slip the
        # cross-Space refusal (resolve_space_id already fails closed).
        _audit_bind(space, agent, "failure", "tampered bound scope")
        raise ScopeSwitchRefused(
            "bound scope is invalid; refusing to rebind inside it")
    if current is not None and current.space != space:
        _audit_bind(space, agent, "failure", "cross-Space rebind refused")
        raise ScopeSwitchRefused(
            "cross-Space rebind refused; bind a new scope at the "
            "activity entry point"
        )
    actor: Actor = (Principal(actor_canonical) if actor_canonical
                    else System(system_reason))
    if space == GLOBAL_SPACE:
        # scope-check-b: explicit can_administer=False / owner_id are
        # honoured in the global bucket too (previously forced True /
        # ignored); omitted keeps the local-admin default.
        scope = Scope(
            space, agent, actor,
            owner=(Principal(owner_canonical)
                   if owner_canonical else _UNSET_OWNER),
            can_administer=(can_administer
                            if can_administer is not None
                            else _UNSET_ADMIN),
        )
    else:
        scope = Scope(
            space,
            agent,
            actor,
            owner=Principal(owner_canonical or actor_canonical or "owner"),
            can_administer=bool(can_administer),
        )
    if current is not None and scope.can_administer \
            and not current.can_administer:
        # scope-check-c: a nested bind never escalates administer
        # beyond the bound scope (explicit True or the global
        # default-by-omission alike); de-escalation stays allowed.
        scope = replace(scope, can_administer=False)
    with push_state(scope=scope):
        _audit_bind(space, agent, "success", "")
        yield scope


def resolve_space_id(explicit: object = None) -> Optional[str]:
    """Space attribution for a downstream execution (e.g. sandbox).

    A bound runtime scope is the authority: it wins over any
    caller/model-supplied ``explicit`` value, so an activity bound to
    one Space can never attribute work to another by passing a
    different id in tool inputs. With no bound scope, a non-blank
    explicit id from a trusted direct caller is used. With neither,
    returns ``None`` -- callers that require attribution (the sandbox
    gate) fail closed; there is no default/fabricated Space here.
    """
    node = _STATE.get()
    try:
        raw_scope = node.state.scope if node is not None else None
    except Exception:  # noqa: BLE001 - tampered node: no attribution
        return None
    if raw_scope is not None:
        # Bound (even tampered) scope wins; invalid reads None,
        # never explicit attribution to another Space.
        scope = current_scope()
        return scope.space if scope is not None else None
    return scope_id_or_none(explicit, allow_global_legacy=True)


@contextmanager
def ensure_space_scope(
    space_id: str = "",
    *,
    agent_id: str = "jarvis",
    system_reason: str = "runtime activity",
) -> Iterator[Scope]:
    """Bind *space_id* unless a scope is already bound.

    Entry points that own an activity (chat tool dispatch, system
    self-checks) call this so downstream execution is attributed to
    the activity's real Space (empty = the ``global_legacy`` bucket,
    as in :func:`bind_space_scope`). An already-bound scope for the
    same Space is reused; a bound scope for a different Space raises
    :class:`ScopeSwitchRefused` -- never silently re-attribute.
    """
    if space_id is None or (isinstance(space_id, str)
                            and not space_id.strip()):
        space = GLOBAL_SPACE
    else:
        judged_space = scope_id_or_none(space_id, allow_global_legacy=True)
        if judged_space is None:
            raise ValueError("space_id is not a valid space id")
        space = judged_space
    current = current_scope()
    if current is not None:
        if current.space != space:
            _audit_bind(space, scope_id_or_none(agent_id) or "jarvis",
                        "failure", "cross-Space rebind refused")
            raise ScopeSwitchRefused(
                "cross-Space rebind refused; bind a new scope at the "
                "activity entry point"
            )
        yield current
        return
    with bind_space_scope(space, agent_id=agent_id,
                          system_reason=system_reason) as scope:
        yield scope


def approval_floor_block(command: str) -> Optional[str]:
    """Approval floor: a reason string if *command* must be blocked outright.

    Deleting the interpreter/venv this runtime runs from is never
    approvable, whatever the approval mode (Hermes runtime_self_protection
    core). Returns ``None`` when the floor does not block.
    """
    hit = command_deletes_runtime(command if isinstance(command, str) else "")
    return hit or None
