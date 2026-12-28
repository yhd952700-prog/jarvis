"""scope-check-c guards: route latch identity, refusal negation,
nested administer cap, tampered bound scope."""
import pytest

from src.common.scope_value import (
    clean_latch_table, refusal_fields_match, route_key_or_none)

SECRET = "sk-" + "A" * 30
TRAY_ROUTE = ("http://127.0.0.1:19052/api/approvals/pending"
              "#abcdef012345")


def test_route_url_identity_restored():
    # label authority tightening (traversal/empty segments) must not
    # kill the tray latch route: URL-shaped keys are latch identities,
    # never opened as paths.
    assert route_key_or_none(TRAY_ROUTE) == TRAY_ROUTE
    assert route_key_or_none("/api/approvals") == "/api/approvals"
    assert route_key_or_none("/a\u00a0b") == "/a b"
    assert route_key_or_none("/cafe\u0301") == "/café"
    assert route_key_or_none("/a\u200bb") is None
    assert route_key_or_none("/a\ufdd0") is None
    assert route_key_or_none("!!!") is None
    assert clean_latch_table(
        {"/good": 150.0}, now=100.0) == {"/good": 150.0}


def test_route_encoded_split_secret():
    assert route_key_or_none("/x?k=%73k-" + "A" * 30) is None
    assert route_key_or_none("/x?k=%2573k-" + "A" * 30) is None
    assert route_key_or_none("/x?k=&#115;k-" + "A" * 30) is None
    assert route_key_or_none("/x s.k-" + "A" * 30) is None
    assert route_key_or_none("/x ghp," + "A" * 30) is None
    assert route_key_or_none("/x?k=" + SECRET) is None
    assert route_key_or_none("/x%20y") == "/x%20y"


def test_clean_garbage_now_fail_closed():
    assert clean_latch_table({"/far": 1e15}, now=float("nan")) == {}
    assert clean_latch_table({"/far": 1e15}, now=float("inf")) == {}
    assert clean_latch_table({"/far": 1e15}, now="x") == {}
    assert clean_latch_table({"/a": 1.0}, now=0.0) == {"/a": 1.0}


def test_refusal_negation_and_variants():
    assert refusal_fields_match(
        403, "session lacks the admin scope for approvals")
    assert refusal_fields_match(403, "LACKS THE ADMIN SCOPE")
    assert refusal_fields_match(403, "lacks the admin-scope")
    assert not refusal_fields_match(
        403, "session no longer lacks the admin scope")
    assert not refusal_fields_match(
        403, "session does not lack the admin scope: "
             "it lacks the admin scope no more")
    assert not refusal_fields_match(403, "lacks the admin scopes")


def test_nested_bind_no_administer_escalation():
    from src.ai.runtime_scope import bind_space_scope

    with bind_space_scope("", can_administer=False) as outer:
        assert outer.can_administer is False
        with bind_space_scope("") as inner:  # omission must not escalate
            assert inner.can_administer is False
        with bind_space_scope("", can_administer=True) as inner:
            assert inner.can_administer is False
    with bind_space_scope("alice-space", actor_id="alice",
                          owner_id="alice",
                          can_administer=False) as outer:
        with bind_space_scope("alice-space", actor_id="mallory",
                              owner_id="mallory",
                              can_administer=True) as inner:
            assert inner.can_administer is False
    with bind_space_scope("alice-space", actor_id="alice",
                          owner_id="alice",
                          can_administer=True) as outer:
        with bind_space_scope("alice-space",
                              can_administer=True) as inner:
            assert inner.can_administer is True


def test_tampered_bound_scope_refuses_rebind():
    from src.ai.runtime_scope import (
        Principal, Scope, ScopeSwitchRefused, bind_space_scope,
        push_state)
    from src.computer.terminal.scope import (
        ScopeError, TerminalScope, _current, bind_scope)

    scope = Scope("alice-space", "jarvis", Principal("alice"),
                  owner=Principal("alice"), can_administer=False)
    token = push_state(scope=scope)
    object.__setattr__(scope, "can_administer", "false")
    try:
        with pytest.raises(ScopeSwitchRefused):
            with bind_space_scope("bob-space", actor_id="bob",
                                  owner_id="bob",
                                  can_administer=True):
                pass
    finally:
        token.reset()

    terminal = TerminalScope("alice-space", "bot1", "s1")
    raw = _current.set(terminal)
    object.__setattr__(terminal, "space_id", "!!!")
    try:
        with pytest.raises(ScopeError):
            with bind_scope(TerminalScope("bob-space")):
                pass
    finally:
        _current.reset(raw)

    # Nested terminal bind keeps the bound bot/session identity.
    with bind_scope(TerminalScope("alice-space", "bot1", "s1")):
        with bind_scope(TerminalScope("alice-space", "bot1", "s1")):
            pass
        with pytest.raises(ScopeError):
            with bind_scope(TerminalScope("alice-space", "bot2", "s1")):
                pass
