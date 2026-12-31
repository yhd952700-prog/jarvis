"""ci-check-a20: membership/eq/isinstance before exact-type faces.

Kwonly + method probe: evil str/int subclasses crashed judged faces
whose membership (``x not in TUPLE``) or equality ran before any
exact-type check, plus isinstance-accepting rate/textile helpers.
Exact-type first, fail-closed; benign exact values unchanged.
"""
import pytest


class EvilStr(str):
    def __eq__(self, other):
        raise RuntimeError("evil")

    __hash__ = str.__hash__

    def __len__(self):
        raise RuntimeError("evil")

    def __iter__(self):
        raise RuntimeError("evil")


class EvilInt(int):
    def __eq__(self, other):
        raise RuntimeError("evil")

    __hash__ = int.__hash__

    def __lt__(self, other):
        raise RuntimeError("evil")

    def __gt__(self, other):
        raise RuntimeError("evil")


def test_evil_membership_faces_fail_closed():
    from src.common import (desktop_value, graph_value, hash_chain,
                            lifecycle_value, ocr_value, planner_value,
                            render_value, validator_value, workflow_value)

    assert render_value.judged_declarative_loop(
        fiber_major=9, react_major=19, frameloop=EvilStr("always"),
        invalidate_source="x", advance_owner="x",
        per_frame_state_update=False, render_priority=0,
        manual_render_owner="x", primitive_disposal_owner="x") is None
    assert render_value.judged_chart_option(
        space_id="s", renderer=EvilStr("canvas"),
        series_types=("line",), data_points=1, formatter_is_code=False,
        dataset_remote=False, remote_approved=False,
        dispose_planned=True) is None
    assert render_value.judged_data_viz_binding(
        space_id="s", version="1.2.3", bundle_source=EvilStr("local"),
        modules=("a",), mark_count=1, renderer="svg",
        source_labelled=True, text_alternative=True,
        colour_sole_encoding=False, transition_ms=0,
        reduced_motion_respected=True) is None
    assert render_value.judged_data_viz_binding(
        space_id="s", version="1.2.3", bundle_source="local",
        modules=("a",), mark_count=1, renderer=EvilStr("svg"),
        source_labelled=True, text_alternative=True,
        colour_sole_encoding=False, transition_ms=0,
        reduced_motion_respected=True) is None
    assert render_value.judged_3d_backend(
        engine=EvilStr("three"), requested="webgl2",
        webgpu_supported=False, init_awaited=False,
        scene_created=False, dispose_plan=True) is None
    assert render_value.judged_3d_backend(
        engine="three", requested=EvilStr("webgl2"),
        webgpu_supported=False, init_awaited=False,
        scene_created=False, dispose_plan=True) is None
    assert workflow_value.judged_dag_schedule(
        False, 1, 2, 0, False, EvilStr("success")) is None
    assert lifecycle_value.kernels_verdict_or_none(
        "entry", EvilStr("pause"), {}, {}) is None
    assert lifecycle_value.kernels_verdict_or_none(
        EvilStr("entry"), "pause", {}, {}) is None
    commit = "a" * 40
    assert graph_value.judged_code_index_state(
        commit, commit, EvilStr("complete")) is None
    assert desktop_value.window_icon_verdict_or_none(
        {}, EvilStr("icon"), {}, has_exc=False) is None
    assert desktop_value.stop_log_verdict_or_none(
        {}, EvilStr("describe"), {}, has_exc=False) is None
    assert desktop_value.platform_verdict_or_none(
        {}, EvilStr("platform"), {}, has_exc=False) is None
    assert validator_value.optional_text_or_none(
        "hi", multiline=EvilInt(1)) is None
    with pytest.raises(ValueError):
        hash_chain.sha256_text("x", errors=EvilStr("strict"))
    assert planner_value.flag_or_none(EvilInt(1)) is None
    assert ocr_value.judged_ocr_engine_run(
        EvilStr("tesseract"), "eng", "registry", 1, 6, 300, 50) is None


def test_evil_rate_and_textile_faces_fail_closed():
    from src.common import rate_counting, textile_summary

    counter = rate_counting.RateCounter("a20-guard")
    with pytest.raises(rate_counting.RateCountingError):
        counter.hit_bucket(EvilStr("k"), capacity=2, refill_rate=1)
    with pytest.raises(rate_counting.RateCountingError):
        counter.hit_moving("k", limit=EvilInt(2), window_seconds=60)
    with pytest.raises(rate_counting.RateCountingError):
        counter.hit_fixed("k", limit=2, window_seconds=60,
                          cost=EvilInt(1))
    with pytest.raises(rate_counting.RateCountingError):
        rate_counting.validate_bucket_params(EvilInt(2), 1)
    with pytest.raises(rate_counting.RateCountingError):
        rate_counting.RateCounter(EvilStr("ns"))
    parser = textile_summary.TextileCounter()
    parser.handle_starttag(EvilStr("p"), [])
    parser.handle_endtag(EvilStr("p"))
    assert parser.tags == [] and parser.stack == []


def test_benign_exact_values_unchanged():
    from src.common import (graph_value, hash_chain, ocr_value,
                            planner_value, rate_counting, render_value,
                            textile_summary, validator_value,
                            workflow_value)

    assert render_value.judged_declarative_loop(
        fiber_major=9, react_major=19, frameloop="always",
        invalidate_source="x", advance_owner="x",
        per_frame_state_update=False, render_priority=0,
        manual_render_owner="x", primitive_disposal_owner="x") == "run"
    assert render_value.judged_3d_backend(
        engine="three", requested="webgl2", webgpu_supported=False,
        init_awaited=False, scene_created=False,
        dispose_plan=True) == "webgl2"
    assert workflow_value.judged_dag_schedule(
        False, 1, 2, 0, False, "success") == "schedule:1"
    commit = "a" * 40
    assert graph_value.judged_code_index_state(
        commit, commit, "complete") == "fresh"
    assert validator_value.optional_text_or_none(
        "hi", multiline=True) == "hi"
    assert len(hash_chain.sha256_text("x")) == 64
    assert planner_value.flag_or_none(1) is True
    assert planner_value.flag_or_none("false") is None
    assert ocr_value.judged_ocr_engine_run(
        "tesseract", "eng", "registry", 1, 6, 300, 50) == "run_local"
    counter = rate_counting.RateCounter("a20-benign")
    assert counter.hit_moving("k", limit=2, window_seconds=60).allowed
    parser = textile_summary.TextileCounter()
    parser.handle_starttag("p", [])
    parser.handle_endtag("p")
    assert parser.tags == ["p"] and parser.para == 1
