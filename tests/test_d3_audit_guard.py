"""D3 audit guard (queue 130, ISC design learned).

D3 binds data to DOM/SVG/Canvas marks via scales, axes and
transitions; it is a low-level toolkit, not a chart product:
accessibility, data provenance and DOM cost belong to the app.
Jarvis renders data viz only under stricter discipline: exact
pinned local bundle (no CDN), registered modules only, bound
to a named Space with labelled source, bounded marks (Canvas
above the SVG budget), text alternative required, colour never
the sole encoding, reduced motion honoured. Garbage is None.
"""
from src.common.render_value import (
    judged_data_viz_binding,
    data_viz_may_render,
)

GOOD = dict(
    space_id="space-1",
    version="7.9.2",
    bundle_source="local",
    modules=("d3-scale", "d3-axis", "d3-shape"),
    mark_count=240,
    renderer="svg",
    source_labelled=True,
    text_alternative=True,
    colour_sole_encoding=False,
    transition_ms=300,
    reduced_motion_respected=True,
)


def test_bounded_labelled_viz_renders():
    assert judged_data_viz_binding(**GOOD) == "render"
    assert data_viz_may_render(**GOOD) is True
    assert judged_data_viz_binding(
        **{**GOOD, "mark_count": 50000,
           "renderer": "canvas"}) == "render"


def test_unpinned_and_cdn_refused():
    assert judged_data_viz_binding(
        **{**GOOD, "version": "^7"}) == "refuse_unpinned_version"
    assert judged_data_viz_binding(
        **{**GOOD, "version": "latest"}) == \
        "refuse_unpinned_version"
    assert judged_data_viz_binding(
        **{**GOOD, "bundle_source": "cdn"}) == \
        "refuse_remote_bundle"


def test_dom_budget_and_modules():
    assert judged_data_viz_binding(
        **{**GOOD, "mark_count": 10001}) == \
        "refuse_svg_mark_budget"
    assert judged_data_viz_binding(
        **{**GOOD, "modules": ("d3-scale", "evil")}) == \
        "refuse_unregistered_module"
    assert judged_data_viz_binding(
        **{**GOOD, "modules": ()}) == \
        "refuse_unregistered_module"


def test_provenance_accessibility_motion():
    assert judged_data_viz_binding(
        **{**GOOD, "space_id": "*"}) == "refuse_unnamed_space"
    assert judged_data_viz_binding(
        **{**GOOD, "source_labelled": False}) == \
        "refuse_unlabelled_source"
    assert judged_data_viz_binding(
        **{**GOOD, "text_alternative": False}) == \
        "refuse_no_text_alternative"
    assert judged_data_viz_binding(
        **{**GOOD, "colour_sole_encoding": True}) == \
        "refuse_colour_sole_encoding"
    assert judged_data_viz_binding(
        **{**GOOD, "transition_ms": 5000}) == \
        "refuse_transition_unbounded"
    assert judged_data_viz_binding(
        **{**GOOD, "reduced_motion_respected": False}) == \
        "refuse_reduced_motion_ignored"


def test_garbage_reads_none_never_renders():
    for bad in ({"space_id": 1}, {"version": 7},
                {"bundle_source": "ftp"},
                {"modules": "d3-scale"},
                {"modules": (1,)},
                {"mark_count": True}, {"mark_count": 0},
                {"renderer": "webgl"},
                {"source_labelled": 1},
                {"text_alternative": "yes"},
                {"colour_sole_encoding": None},
                {"transition_ms": -1},
                {"reduced_motion_respected": 0}):
        assert judged_data_viz_binding(**{**GOOD, **bad}) is None
        assert data_viz_may_render(**{**GOOD, **bad}) is False
