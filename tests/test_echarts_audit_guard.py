"""ECharts audit guard (queue 129, Apache-2.0 design learned).

ECharts renders interactive charts from a declarative option
object: series types, dataset, visualMap, tooltip formatters
that may be JavaScript functions, canvas or SVG renderer,
progressive rendering for large data. Jarvis charts render
only under stricter discipline: bound to a named Space, one
chart authority, registered series types, bounded data
points, option is data not code (function formatters
refused), remote dataset needs owner approval. Garbage
reads None and never renders.
"""
from src.common.render_value import (
    chart_option_may_render,
    judged_chart_option,
)

GOOD = dict(
    space_id="space-1",
    renderer="canvas",
    series_types=("line", "bar"),
    data_points=1200,
    formatter_is_code=False,
    dataset_remote=False,
    remote_approved=False,
    dispose_planned=True,
)


def test_bounded_option_in_space_renders():
    assert judged_chart_option(**GOOD) == "render"
    assert chart_option_may_render(**GOOD) is True
    assert judged_chart_option(
        **{**GOOD, "renderer": "svg"}) == "render"
    assert judged_chart_option(
        **{**GOOD, "dataset_remote": True,
           "remote_approved": True}) == "render"


def test_code_formatter_and_unapproved_remote_refused():
    assert judged_chart_option(
        **{**GOOD, "formatter_is_code": True}) == \
        "refuse_formatter_is_code"
    assert judged_chart_option(
        **{**GOOD, "dataset_remote": True}) == \
        "refuse_remote_dataset_unapproved"


def test_unregistered_series_and_oversize_refused():
    assert judged_chart_option(
        **{**GOOD, "series_types": ("line", "custom-js")}) == \
        "refuse_unregistered_series_type"
    assert judged_chart_option(
        **{**GOOD, "series_types": ()}) == \
        "refuse_no_series"
    assert judged_chart_option(
        **{**GOOD, "data_points": 100001}) == \
        "refuse_data_points_out_of_bounds"
    assert judged_chart_option(
        **{**GOOD, "dispose_planned": False}) == \
        "refuse_no_dispose_plan"


def test_unnamed_space_refused():
    assert judged_chart_option(
        **{**GOOD, "space_id": " "}) == "refuse_unnamed_space"
    assert judged_chart_option(
        **{**GOOD, "space_id": "*"}) == "refuse_unnamed_space"


def test_garbage_reads_none_never_renders():
    for bad in ({"space_id": 1}, {"renderer": "webgl"},
                {"series_types": "line"},
                {"series_types": ["line"]},
                {"data_points": True},
                {"data_points": -1},
                {"formatter_is_code": 1},
                {"dataset_remote": "yes"},
                {"remote_approved": None},
                {"dispose_planned": 0}):
        assert judged_chart_option(**{**GOOD, **bad}) is None
        assert chart_option_may_render(**{**GOOD, **bad}) is False
