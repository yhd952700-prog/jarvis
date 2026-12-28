"""Hermes runtime core port: Space scope binding + approval floor (negative first)."""
import os
import sys

import pytest

from src.ai.runtime_scope import (
    GLOBAL_SPACE,
    Principal,
    Scope,
    ScopeSwitchRefused,
    System,
    bind_space_scope,
    carry,
    current_scope,
    push_state,
)
from src.ai.runtime_self_protection import command_deletes_runtime, is_protected_path


def test_bind_space_scope_visible_and_reset():
    assert current_scope() is None
    with bind_space_scope("space-a", agent_id="emp-1", actor_id="owner-1"):
        scope = current_scope()
        assert scope.space == "space-a"
        assert scope.agent == "emp-1"
        assert scope.can_administer is False
    assert current_scope() is None


def test_cross_space_rebind_refused():
    with bind_space_scope("space-a", agent_id="emp-1"):
        with pytest.raises(ScopeSwitchRefused):
            with bind_space_scope("space-b", agent_id="emp-1"):
                pass
        # same space nested bind (turn) is allowed
        with bind_space_scope("space-a", agent_id="emp-1"):
            assert current_scope().space == "space-a"


def test_global_legacy_empty_space():
    # Exact canonical global_legacy is the real unscoped Space
    # bucket (empty space_id binds it too); refusing it as a Space
    # broke every unscoped goal run (CI 52300609114). Shadow
    # spellings and the agent position stay refused, as does the
    # session/bot identity position (session-check-j).
    with bind_space_scope(GLOBAL_SPACE, agent_id="emp-1"):
        assert current_scope().space == GLOBAL_SPACE
    assert Scope(GLOBAL_SPACE, "emp-1", System("boot")).is_global
    with pytest.raises(ValueError):
        Scope("ｇｌｏｂａｌ＿ｌｅｇａｃｙ", "emp-1", System("boot"))
    with pytest.raises(ValueError):
        Scope(GLOBAL_SPACE, GLOBAL_SPACE, System("boot"))
    with bind_space_scope("", agent_id="emp-1"):
        assert current_scope().space == GLOBAL_SPACE
    with bind_space_scope("space-a", agent_id="emp-1"):
        with pytest.raises(ScopeSwitchRefused):
            with bind_space_scope("", agent_id="emp-1"):
                pass


def test_non_global_scope_must_name_owner_and_admin():
    with pytest.raises(ValueError):
        Scope("space-a", "emp-1", System("boot"))
    ok = Scope("space-a", "emp-1", System("boot"),
               owner=Principal("owner-1"), can_administer=False)
    assert ok.space == "space-a"


def test_push_pop_out_of_order_never_splits_scope():
    outer = push_state(scope=Scope(GLOBAL_SPACE, "emp-1", System("boot")))
    inner = push_state(scope=Scope("space-a", "emp-1", System("boot"),
                                   owner=Principal("o"), can_administer=False))
    # Upstream semantics: leaving a bound Space scope from inside it is
    # refused; only the bind that entered it can reset it.
    with pytest.raises(ScopeSwitchRefused):
        outer.reset()
    assert current_scope().space == "space-a"
    inner.reset()
    outer.reset()
    assert current_scope() is None


def test_carry_preserves_scope_across_thread():
    import threading

    seen = []
    with bind_space_scope("space-a", agent_id="emp-1"):
        t = threading.Thread(target=carry(lambda: seen.append(current_scope().space)))
        t.start(); t.join()
    assert seen == ["space-a"]


def test_approval_floor_blocks_deleting_own_runtime():
    exe = sys.executable
    assert command_deletes_runtime(f"rm -rf {os.path.dirname(exe)}")
    assert command_deletes_runtime(f"sudo rm {exe}")
    assert is_protected_path(exe)
    assert is_protected_path(sys.prefix)


def test_approval_floor_allows_other_paths():
    assert not command_deletes_runtime("rm -rf /tmp/some-project-venv")
    assert not command_deletes_runtime("ls -la")
    assert not is_protected_path("/tmp/some-project-venv/bin/python")


# --- wiring: AgentRuntime + ResidentPump (default-effective) ---

def test_agent_runtime_cross_space_run_refused_before_execution():
    from src.ai.agent_runtime import AgentRuntime

    runtime = AgentRuntime(space_id="space-a")
    with bind_space_scope("space-b", agent_id="emp-1"):
        with pytest.raises(ScopeSwitchRefused):
            runtime.run_goal("do a thing")


def test_resident_pump_binds_scope_and_refuses_cross_space_and_floor():
    import asyncio

    from src.ai.resident_pump import ResidentPump

    seen = []

    def executor(item, route):
        seen.append(current_scope().space)
        return {"status": "completed", "output": "ok"}

    class Q:
        def submit(self, item):
            return {"id": item.get("id", "x")}

        def status(self):
            return {}

    pump = ResidentPump("bot-1", queue=Q(), executor=executor, space_id="space-a")
    assert asyncio.run(pump._run_item({"id": "1", "goal_id": "g1"})) == "completed"
    assert seen == ["space-a"]
    # cross-Space item: executor never runs for it
    assert asyncio.run(pump._run_item(
        {"id": "2", "goal_id": "g2", "space_id": "space-b"})) == "failed"
    assert seen == ["space-a"]
    # approval floor: deleting own runtime is blocked, not approvable
    assert asyncio.run(pump._run_item(
        {"id": "3", "goal_id": "g3",
         "command": f"rm -rf {os.path.dirname(sys.executable)}"})) == "failed"
    assert seen == ["space-a"]
