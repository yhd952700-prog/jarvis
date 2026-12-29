"""Three.js audit guard (queue 110, MIT design learned).

Jarvis 3D (boot particles, Space office, mascots) runs on one
engine only. A scene may render only with the exact pinned
three revision (caret ranges never float: 0.x minors are
breaking), a named renderer, bounded pixel ratio, explicit
dispose-on-unmount (three.js resources are manual), and
low-spec degradation limited to fps/particles/shadows.
Garbage reads None and never renders.
"""
from src.common.render_value import (
    judged_three_scene,
    three_scene_may_render,
)

GOOD = dict(
    revision="0.188.0",
    renderer="webgl2",
    engines=("three",),
    pixel_ratio=2.0,
    dispose_on_unmount=True,
    degrade=("fps", "particles"),
)


def test_pinned_scene_renders():
    assert judged_three_scene(**GOOD) == "render"
    assert three_scene_may_render(**GOOD) is True
    assert judged_three_scene(
        **{**GOOD, "renderer": "webgpu", "degrade": ()}) == "render"


def test_unpinned_or_floating_revision_refused():
    for rev in ("^0.188.0", "latest", "0.187.0", "r188", ""):
        assert judged_three_scene(
            **{**GOOD, "revision": rev}) == "refuse_unpinned_revision"
        assert three_scene_may_render(
            **{**GOOD, "revision": rev}) is False


def test_second_engine_and_unknown_renderer_refused():
    assert judged_three_scene(
        **{**GOOD, "engines": ("three", "babylon")}
    ) == "refuse_second_engine"
    assert judged_three_scene(
        **{**GOOD, "engines": ()}) == "refuse_second_engine"
    assert judged_three_scene(
        **{**GOOD, "renderer": "canvas2d"}
    ) == "refuse_unknown_renderer"


def test_disposal_pixel_ratio_and_degrade_bounds():
    assert judged_three_scene(
        **{**GOOD, "dispose_on_unmount": False}
    ) == "refuse_no_disposal"
    assert judged_three_scene(
        **{**GOOD, "pixel_ratio": 4.0}) == "refuse_pixel_ratio"
    assert judged_three_scene(
        **{**GOOD, "pixel_ratio": 0}) == "refuse_pixel_ratio"
    assert judged_three_scene(
        **{**GOOD, "degrade": ("mascot",)}
    ) == "refuse_degrade_scope"
    assert judged_three_scene(
        **{**GOOD, "degrade": ("shadows", "geometry")}
    ) == "refuse_degrade_scope"


def test_garbage_reads_none_never_renders():
    for bad in (
        {**GOOD, "revision": 188},
        {**GOOD, "renderer": None},
        {**GOOD, "engines": "three"},
        {**GOOD, "pixel_ratio": "2"},
        {**GOOD, "pixel_ratio": True},
        {**GOOD, "dispose_on_unmount": "yes"},
        {**GOOD, "degrade": "fps"},
        {**GOOD, "degrade": (1,)},
    ):
        assert judged_three_scene(**bad) is None
        assert three_scene_may_render(**bad) is False
