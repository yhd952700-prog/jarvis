"""R3F audit guard (queue 114, MIT design learned).

React Three Fiber renders three.js declaratively: frameloop
always/demand/never, demand only draws after invalidate(),
never hands the loop to an advance() owner, per-frame state
updates re-render React 60x/s (refs instead), a positive
render priority takes over rendering so a named owner must
call gl.render itself, primitives are never auto-disposed,
and fiber/react majors pair (9<->19, 8<->18). Jarvis
declarative 3D loops run only under the same discipline;
three.js stays the sole 3D engine. Garbage reads None.
"""
from src.common.render_value import (
    judged_declarative_loop,
    declarative_loop_may_run,
)

GOOD = dict(
    fiber_major=9,
    react_major=19,
    frameloop="demand",
    invalidate_source="employee_state_changed",
    advance_owner="",
    per_frame_state_update=False,
    render_priority=0,
    manual_render_owner="",
    primitive_disposal_owner="scene-teardown",
)


def test_demand_loop_with_invalidate_source_runs():
    assert judged_declarative_loop(**GOOD) == "run"
    assert declarative_loop_may_run(**GOOD) is True
    assert judged_declarative_loop(
        **{**GOOD, "frameloop": "always",
           "invalidate_source": ""}) == "run"


def test_demand_without_source_and_never_without_owner_refused():
    assert judged_declarative_loop(
        **{**GOOD, "invalidate_source": ""}
    ) == "refuse_demand_without_invalidate"
    assert judged_declarative_loop(
        **{**GOOD, "frameloop": "never",
           "invalidate_source": "", "advance_owner": ""}
    ) == "refuse_never_without_advance_owner"
    assert judged_declarative_loop(
        **{**GOOD, "frameloop": "never",
           "invalidate_source": "",
           "advance_owner": "boot-driver"}) == "run"


def test_per_frame_state_and_priority_takeover_refused():
    assert judged_declarative_loop(
        **{**GOOD, "per_frame_state_update": True}
    ) == "refuse_per_frame_state_update"
    assert judged_declarative_loop(
        **{**GOOD, "render_priority": 1}
    ) == "refuse_priority_without_render_owner"
    assert judged_declarative_loop(
        **{**GOOD, "render_priority": 1,
           "manual_render_owner": "effect-composer"}) == "run"


def test_version_pairing_and_primitive_disposal_refused():
    assert judged_declarative_loop(
        **{**GOOD, "react_major": 18}
    ) == "refuse_version_pairing"
    assert judged_declarative_loop(
        **{**GOOD, "fiber_major": 8, "react_major": 18}
    ) == "run"
    assert judged_declarative_loop(
        **{**GOOD, "primitive_disposal_owner": ""}
    ) == "refuse_primitive_without_disposal_owner"


def test_garbage_reads_none_never_runs():
    for bad in (
        {**GOOD, "fiber_major": "9"},
        {**GOOD, "fiber_major": True},
        {**GOOD, "react_major": 19.0},
        {**GOOD, "frameloop": "sometimes"},
        {**GOOD, "invalidate_source": 1},
        {**GOOD, "advance_owner": None},
        {**GOOD, "per_frame_state_update": 0},
        {**GOOD, "render_priority": "1"},
        {**GOOD, "render_priority": True},
        {**GOOD, "manual_render_owner": None},
        {**GOOD, "primitive_disposal_owner": None},
    ):
        assert judged_declarative_loop(**bad) is None
        assert declarative_loop_may_run(**bad) is False
