"""Session check d: runtime turn-scope session shapes fail-closed."""
import pytest
from src.ai.runtime_scope import (
    Fence, Group, Principal, Scope, System, bind_space_scope,
    current_scope, ensure_space_scope, pop_state, push_state,
    resolve_space_id,
)

HUGE = "x" * 100000
SECRET = "SECRET-VALUE"

def test_principal_group_system_judged():
    for bad in ["  ", "a\n" + SECRET, HUGE, "role:admin", ["alice"], None, 123]:
        with pytest.raises((ValueError, TypeError)):
            Principal(bad)
    assert Principal(" human:alice ").id == "alice"
    for bad in ["  ", "a\nb", HUGE, ["g"]]:
        with pytest.raises((ValueError, TypeError)):
            Group(bad)
    for bad in ["  ", "a\n" + SECRET, HUGE, ["boot"]]:
        with pytest.raises((ValueError, TypeError)):
            System(bad)
    assert System("boot probe").reason == "boot probe"

def test_scope_and_turn_session_judged():
    base = Scope("global_legacy", "emp-1", Principal("owner"))
    for space, agent in [("a\nb", "emp-1"), (HUGE, "emp-1"),
                         ("global_legacy", HUGE), ("global_legacy", "a b"),
                         (["s"], "emp-1"), ("global_legacy", ["a"])]:
        with pytest.raises((ValueError, TypeError)):
            Scope(space, agent, Principal("owner"),
                  owner=Principal("o"), can_administer=False)
    for session, turn in [(HUGE, "t1"), ("s1", "t\n" + SECRET),
                          (["s"], "t1"), ("s1", ["t"]), ("  ", "t1")]:
        with pytest.raises((ValueError, TypeError)):
            base.for_turn(session, turn, Fence(1, 1))
    ok = base.for_turn("sess-1", "turn-1", Fence(1, 2))
    assert ok.session == "sess-1" and ok.turn == "turn-1"
    with pytest.raises((ValueError, TypeError)):
        Fence(10 ** 30, 1)
    with pytest.raises((ValueError, TypeError)):
        base.for_turn("s1", "t1", "not-a-fence")

def test_bind_and_ensure_judge_inputs():
    for kw in [{"space_id": ["x"]}, {"space_id": HUGE},
               {"space_id": "a\nb"}, {"agent_id": ["x"]},
               {"agent_id": HUGE}, {"agent_id": "a b"},
               {"system_reason": HUGE}, {"system_reason": "a\n" + SECRET},
               {"system_reason": ["boot"]}]:
        with pytest.raises((ValueError, TypeError)):
            with bind_space_scope(**kw):
                pass
        assert current_scope() is None
    with pytest.raises((ValueError, TypeError)):
        with ensure_space_scope(["x"]):
            pass
    with bind_space_scope(" space-a ", agent_id="emp-1", actor_id="alice"):
        assert current_scope().space == "space-a"

def test_resolve_and_push_pop_judged():
    assert resolve_space_id(HUGE) is None
    assert resolve_space_id("a\n" + SECRET) is None
    assert resolve_space_id(["space-a"]) is None
    assert resolve_space_id(" space-a ") == "space-a"
    with pytest.raises((ValueError, TypeError)):
        push_state(scope="not-a-scope")
    with pytest.raises((ValueError, TypeError)):
        push_state(unknown_field=1)
    assert current_scope() is None
    with pytest.raises((ValueError, TypeError)):
        pop_state("not-a-token")
    tok = push_state(scope=Scope("global_legacy", "emp-1", System("boot")))
    assert current_scope().agent == "emp-1"
    tok.reset()
    assert current_scope() is None

def test_errors_do_not_echo_garbage():
    for fn in [lambda: Principal("a\n" + SECRET),
               lambda: Scope(HUGE, "emp-1", Principal("o"),
                             owner=Principal("o"), can_administer=False)]:
        try:
            fn()
        except (ValueError, TypeError) as exc:
            assert SECRET not in str(exc)
            assert len(str(exc)) < 300
        else:
            raise AssertionError("garbage accepted")
    try:
        with bind_space_scope("space-a", agent_id="emp-1"):
            with bind_space_scope("b\n" + SECRET, agent_id="emp-1"):
                pass
    except Exception as exc:
        assert SECRET not in str(exc)
