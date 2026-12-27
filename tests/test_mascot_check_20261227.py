"""mascot-check 2026-12-27 guard: residual mascot surfaces fail closed."""
import pytest

import src.avatar_state.engine as eng
from src.avatar_state import presentation as pres
from src.avatar_state.engine import AvatarEvent, AvatarState, AvatarStateEngine
from src.common.mascot_value import detail_or_empty, payload_or_none


@pytest.fixture(autouse=True)
def _duration(monkeypatch):
    monkeypatch.setattr(eng, "bounded_duration", lambda v, low=0.0: float(v))


class Evil(dict):
    def items(self):
        raise RuntimeError("SECRET")
    def get(self, k, d=None):
        raise RuntimeError("SECRET")


def test_payload_detail_secret_keys_drop_any_depth():
    assert payload_or_none({"api_key": "SECRET", "nested": {"token": "S2"},
                            "token_count": 3, "prompt": "hi"}) == {
        "nested": {}, "token_count": 3, "prompt": "hi"}
    assert detail_or_empty({"api_key": "SECRET", "reason": "r"}) == {"reason": "r"}
    ev = AvatarEvent(agent_id="a", type="task.started",
                     payload={"password": "SECRET", "step": "s"})
    assert dict(ev.payload) == {"step": "s"}
    assert "SECRET" not in str(ev.to_dict())


def test_evil_mapping_hooks_never_run():
    assert payload_or_none(Evil(a=1)) is None
    assert detail_or_empty(Evil(reason="r")) == {}
    with pytest.raises(ValueError):
        AvatarEvent(agent_id="a", type="task.started", payload=Evil(a=1))


def _verdict(**kw):
    v = {"badge": {"icon": "gear", "tone": "active"},
         "animation_class": "mascot-anim-working",
         "reduced_motion_class": "mascot-static",
         "static_badge": "工作中", "activity_badge": None,
         "detail_keys": []}
    v.update(kw)
    return v


def test_presentation_verdict_judged(monkeypatch):
    for bad in (_verdict(badge={"icon": {"api_key": "SECRET"}, "tone": "x"}),
                _verdict(animation_class="y" * 100000),
                _verdict(static_badge="false"),
                _verdict(detail_keys=["evil_key"]),
                _verdict(activity_badge={"icon": "people"}),
                "garbage", None):
        monkeypatch.setattr(pres, "_present_batch", lambda items, b=bad: [b])
        with pytest.raises(ValueError):
            pres.presentation_for("jarvis-family-01", AvatarState.WORKING)


def test_presentation_inputs_judged(monkeypatch):
    monkeypatch.setattr(pres, "_present_batch", lambda items: [_verdict()])
    for bad_state in ("working", None, 123):
        with pytest.raises(ValueError):
            pres.presentation_for("jarvis-family-01", bad_state)
    out = pres.presentation_for("x" * 100000, AvatarState.WORKING,
                                activity=Evil(type="collaborating"),
                                detail=Evil(prompt="hi"))
    assert out["avatar_id"] == ""
    out = pres.presentation_for("jarvis-family-01", AvatarState.WORKING)
    assert out["badge"]["icon"] == "gear" and out["static_badge"] == "工作中"


def test_prune_and_subscribe_garbage_rejected():
    e = AvatarStateEngine(clock=lambda: 1000.0)
    for bad in ("false", None, float("nan"), {"x": 1}, True):
        with pytest.raises(ValueError):
            e.prune_terminal(bad)
    assert e.prune_terminal(1000.0) == 0
    with pytest.raises(ValueError):
        e.subscribe(lambda s, ev: None, agent_id={"api_key": "SECRET"})
    with pytest.raises(ValueError):
        e.subscribe(lambda s, ev: None, agent_id="x" * 100000)
    e.subscribe(lambda s, ev: None, agent_id="a1")
