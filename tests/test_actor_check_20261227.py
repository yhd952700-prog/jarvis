"""Actor-check guard: garbage actor never bypasses, echoes, or rides."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SECRET = "SECRET123"


class _FakeHuman:
    def __str__(self):
        return "human"


def test_protected_paths_fake_human_does_not_bypass():
    from src.security import protected_paths as pp

    p = os.path.join(pp._roots().data, "master.key")
    assert pp.protected_reason(p)
    assert pp.check_write_blocked(p, actor=_FakeHuman())
    assert pp.check_write_blocked(p, actor={"api_key": SECRET})
    assert pp.check_write_blocked(p, actor="ai")
    assert pp.check_write_blocked(p, actor="human") is None
    assert pp.note_write(p, actor=_FakeHuman())


def test_world_actor_error_never_echoes_garbage():
    from src.ai.world_interface import WorldInterface

    for bad in ({"api_key": SECRET}, ["human"], 42, None, "HUMAN", " human "):
        try:
            WorldInterface(actor=bad)
        except ValueError as exc:
            assert SECRET not in str(exc)
        else:  # pragma: no cover
            raise AssertionError(f"garbage actor accepted: {bad!r}")
    WorldInterface(actor="human")
    WorldInterface(actor="autonomous")


def test_gate_garbage_identity_denied_not_allowed_or_crash():
    from src.dual_engine.gate import (
        GateContext,
        SidecarCall,
        evaluate_sidecar_call,
    )

    call = SidecarCall(operation="read", category="query")
    for ctx in (
        GateContext(company_id="c1", space_id="s1", bot_id="b1",
                    actor={"api_key": SECRET}),
        GateContext(company_id="c1", space_id=["s1"], bot_id="b1",
                    actor="alice"),
        GateContext(company_id={"x": SECRET}, space_id="s1", bot_id="b1",
                    actor="alice"),
        GateContext(company_id="c1", space_id="s1", bot_id=True,
                    actor="alice"),
    ):
        decision = evaluate_sidecar_call(
            ctx, call, space_company={"s1": "c1"}, bot_space={"b1": "s1"})
        assert decision.status == "denied", decision
        assert SECRET not in decision.detail
    ok = GateContext(company_id="c1", space_id="s1", bot_id="b1",
                     actor="alice")
    assert evaluate_sidecar_call(
        ok, call, space_company={"s1": "c1"},
        bot_space={"b1": "s1"}).status == "allowed"


def test_usage_grouping_actor_garbage_never_rides():
    from src.dual_engine.usage_grouping import _encode_events

    _facts, names = _encode_events([{
        "actor": {"api_key": SECRET}, "model": {"x": SECRET},
        "session_id": ["s"], "correlation_id": {"y": SECRET},
    }])
    assert not any(SECRET in name for name in names)
    _facts, names = _encode_events([{
        "actor": "alice", "model": "m1", "session_id": "s1",
        "correlation_id": "c1",
    }])
    assert "alice" in names
