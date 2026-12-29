"""Chart.js audit guard (queue 131, MIT design learned).

Canvas charts: eight registered types, performant for large
data because canvas avoids thousands of DOM nodes, but canvas
is invisible to screen readers and a canvas cannot be reused
until the old chart is destroyed. Jarvis stricter: named
Space, registered type only, bounded datasets/points,
decimation required past the point budget, text alternative
required, reduced-motion disables animation, destroy plan
required, registered plugins only, garbage None never draws.
"""
from src.common.render_value import (
    canvas_chart_may_draw,
    judged_canvas_chart,
)

GOOD = dict(
    space_id="space-1",
    chart_type="line",
    dataset_count=2,
    point_count=120,
    decimation=False,
    text_alternative=True,
    animation=True,
    reduced_motion=False,
    destroy_on_unmount=True,
    plugin_count=0,
    plugins_registered=True,
)


def test_registered_chart_draws():
    assert judged_canvas_chart(**GOOD) == "draw"
    assert canvas_chart_may_draw(**GOOD) is True
    for chart_type in ("bar", "doughnut", "pie", "radar",
                       "polarArea", "bubble", "scatter"):
        assert judged_canvas_chart(
            **{**GOOD, "chart_type": chart_type}) == "draw"


def test_unregistered_type_and_unnamed_space_refused():
    assert judged_canvas_chart(
        **{**GOOD, "chart_type": "sankey"}
    ) == "refuse_unregistered_chart_type"
    for space in ("", "*", "  "):
        assert judged_canvas_chart(
            **{**GOOD, "space_id": space}) == "refuse_unnamed_space"


def test_canvas_blind_spots_refused():
    assert judged_canvas_chart(
        **{**GOOD, "text_alternative": False}
    ) == "refuse_no_text_alternative"
    assert judged_canvas_chart(
        **{**GOOD, "destroy_on_unmount": False}
    ) == "refuse_no_destroy_plan"
    assert judged_canvas_chart(
        **{**GOOD, "reduced_motion": True}
    ) == "refuse_animation_ignores_reduced_motion"
    assert judged_canvas_chart(
        **{**GOOD, "reduced_motion": True, "animation": False}
    ) == "draw"
    assert judged_canvas_chart(
        **{**GOOD, "plugin_count": 2, "plugins_registered": False}
    ) == "refuse_unregistered_plugins"


def test_bounds_and_decimation():
    assert judged_canvas_chart(
        **{**GOOD, "dataset_count": 17}
    ) == "refuse_dataset_count_out_of_bounds"
    assert judged_canvas_chart(
        **{**GOOD, "dataset_count": 0}
    ) == "refuse_dataset_count_out_of_bounds"
    assert judged_canvas_chart(
        **{**GOOD, "point_count": 100001}
    ) == "refuse_point_count_out_of_bounds"
    assert judged_canvas_chart(
        **{**GOOD, "point_count": 20000}
    ) == "refuse_decimation_required"
    assert judged_canvas_chart(
        **{**GOOD, "point_count": 20000, "decimation": True}
    ) == "draw"
    assert judged_canvas_chart(
        **{**GOOD, "point_count": 10000}) == "draw"


def test_garbage_reads_none_never_draws():
    for bad in (
        {**GOOD, "space_id": 1},
        {**GOOD, "chart_type": None},
        {**GOOD, "dataset_count": "2"},
        {**GOOD, "point_count": True},
        {**GOOD, "point_count": -1},
        {**GOOD, "decimation": "yes"},
        {**GOOD, "text_alternative": 1},
        {**GOOD, "plugin_count": -1},
    ):
        assert judged_canvas_chart(**bad) is None
        assert canvas_chart_may_draw(**bad) is False
