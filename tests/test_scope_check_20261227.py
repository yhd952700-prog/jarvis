"""scope-check guards: admin latch / terminal require / runtime tamper."""
import asyncio

import pytest


def _refusal():
    class R(Exception):
        status = 403
        message = "lacks the admin scope"
    return R()


def test_admin_status_must_be_real_int_403():
    from src.integrations.openmausbot.admin_scope import lacks_admin_scope
    assert lacks_admin_scope({"status": 403, "message": "lacks the admin scope"})
    assert not lacks_admin_scope({"status": 403.0, "message": "lacks the admin scope"})
    assert not lacks_admin_scope({"status": "403", "message": "lacks the admin scope"})
    assert not lacks_admin_scope({"status": 403, "message": "x" * 5000 + "lacks the admin scope"})


def test_admin_evil_property_does_not_crash_or_leak():
    from src.integrations.openmausbot.admin_scope import lacks_admin_scope
    class Evil:
        @property
        def status(self):
            raise RuntimeError("SECRET-STATUS")
        message = "lacks the admin scope"
    assert lacks_admin_scope(Evil()) is False


def test_admin_route_judged_no_crash_no_secret_latch():
    from src.integrations.openmausbot import admin_scope as A
    A.reset_refused_routes()
    async def ok():
        return "ok"
    for route in [["SECRET"], {"a": "SECRET"}, None, 123, "x" * 5000, "a\nSECRET", ""]:
        with pytest.raises(ValueError) as ei:
            asyncio.run(A.unless_refused(route, ok, "refused"))
        assert "SECRET" not in str(ei.value)
    assert A._refused == {}


def test_admin_tampered_latch_fail_closed():
    from src.integrations.openmausbot import admin_scope as A
    async def ok():
        return "ok"
    for exp in ["SECRET", [1], float("inf"), float("nan"), True, None]:
        A.reset_refused_routes()
        A._refused["r"] = exp
        assert asyncio.run(A.unless_refused("r", ok, "refused")) == "ok"
        assert "r" not in A._refused


def test_admin_eviction_tampered_and_request_shape():
    from src.integrations.openmausbot import admin_scope as A
    A.reset_refused_routes()
    for i in range(128):
        A._refused[f"r{i}"] = "SECRET" if i == 0 else 0
    async def refuse():
        raise _refusal()
    assert asyncio.run(A.unless_refused("new", refuse, "refused")) == "refused"
    A.reset_refused_routes()
    with pytest.raises(TypeError):
        asyncio.run(A.unless_refused("r", None, "refused"))
    with pytest.raises(TypeError):
        asyncio.run(A.unless_refused("r", lambda: 42, "refused"))


def test_terminal_require_no_repr_leak():
    from src.computer.terminal.scope import TerminalScope, bind_scope, require_scope
    with bind_scope(TerminalScope("space1")):
        for bad in [["SECRET"], {"k": "SECRET"}, "x" * 5000]:
            with pytest.raises(Exception) as ei:
                require_scope(bad)
            assert "SECRET" not in str(ei.value)
            assert len(str(ei.value)) < 200


def test_runtime_tampered_scope_fail_closed():
    from src.ai.runtime_scope import (
        Principal, Scope, current_scope, push_state, resolve_space_id)
    s = Scope("space1", "agent1", Principal("owner"),
              owner=Principal("owner"), can_administer=False)
    object.__setattr__(s, "space", ["SECRET"])
    object.__setattr__(s, "can_administer", "false")
    with pytest.raises(TypeError):
        push_state(scope=s)
    # Even if forced into the context var, readers fail closed.
    from src.ai import runtime_scope as RS
    token = RS._STATE.set(RS._Node(RS.ScopeState.__new__(RS.ScopeState),
                                   RS._Change({"scope": s}, None), None))
    # ScopeState tampered scope attr
    node = RS._STATE.get()
    object.__setattr__(node.state, "scope", s)
    try:
        assert current_scope() is None
        assert resolve_space_id("other") is None
    finally:
        RS._STATE.reset(token)
