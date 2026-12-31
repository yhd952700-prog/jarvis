"""HyperFrames audit guard (queue 140, Apache-2.0 design learned).

HyperFrames turns HTML/CSS/media plus seekable animation
(GSAP/CSS/Lottie/Three.js/Anime.js/WAAPI) into deterministic
MP4: headless Chrome seeks each frame, FFmpeg encodes, same
input same video. Jarvis renders HTML video only under
stricter discipline: bound to a named Space, registered
animation runtime only, animation must be seekable and
deterministic (wall-clock/random refused), duration/fps/
resolution bounded, remote assets and publishing need owner
approval, renderer sandboxed with no network. Garbage reads
None and never renders.
"""
from src.common.render_value import (
    html_video_may_render,
    judged_html_video_render,
)

GOOD = dict(
    space_id="space-1",
    runtime="gsap",
    seekable=True,
    deterministic=True,
    duration_seconds=30,
    fps=30,
    width=1920,
    height=1080,
    remote_assets=False,
    remote_approved=False,
    sandboxed=True,
    network_allowed=False,
    publish=False,
    publish_approved=False,
)


def test_seekable_deterministic_in_space_renders():
    assert judged_html_video_render(**GOOD) == "render"
    assert html_video_may_render(**GOOD) is True
    assert judged_html_video_render(
        **{**GOOD, "runtime": "css", "duration_seconds": 600,
           "fps": 60, "width": 3840, "height": 2160}) == "render"
    assert judged_html_video_render(
        **{**GOOD, "remote_assets": True,
           "remote_approved": True,
           "publish": True,
           "publish_approved": True}) == "render"


def test_unregistered_runtime_and_unseekable_refused():
    assert judged_html_video_render(
        **{**GOOD, "runtime": "eval-script"}) == \
        "refuse_unregistered_runtime"
    assert judged_html_video_render(
        **{**GOOD, "seekable": False}) == "refuse_not_seekable"
    assert judged_html_video_render(
        **{**GOOD, "deterministic": False}) == \
        "refuse_not_deterministic"


def test_bounds_sandbox_network_refused():
    assert judged_html_video_render(
        **{**GOOD, "duration_seconds": 601}) == \
        "refuse_duration_out_of_bounds"
    assert judged_html_video_render(
        **{**GOOD, "fps": 61}) == "refuse_fps_out_of_bounds"
    assert judged_html_video_render(
        **{**GOOD, "width": 3841}) == \
        "refuse_resolution_out_of_bounds"
    assert judged_html_video_render(
        **{**GOOD, "sandboxed": False}) == "refuse_not_sandboxed"
    assert judged_html_video_render(
        **{**GOOD, "network_allowed": True}) == \
        "refuse_network_allowed"


def test_remote_and_publish_need_approval():
    assert judged_html_video_render(
        **{**GOOD, "remote_assets": True}) == \
        "refuse_remote_assets_unapproved"
    assert judged_html_video_render(
        **{**GOOD, "publish": True}) == \
        "refuse_publish_unapproved"
    assert judged_html_video_render(
        **{**GOOD, "space_id": "*"}) == "refuse_unnamed_space"


def test_garbage_reads_none_never_renders():
    for bad in ({"space_id": 1}, {"runtime": None},
                {"seekable": 1}, {"deterministic": "yes"},
                {"duration_seconds": True}, {"fps": 29.97},
                {"width": -1}, {"height": "1080"},
                {"remote_assets": 0},
                {"remote_approved": None},
                {"sandboxed": "true"},
                {"network_allowed": 0},
                {"publish": "no"},
                {"publish_approved": 1}):
        assert judged_html_video_render(**{**GOOD, **bad}) is None
        assert html_video_may_render(**{**GOOD, **bad}) is False
