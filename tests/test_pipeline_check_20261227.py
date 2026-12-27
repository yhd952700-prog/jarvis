"""pipeline-check: judge pipeline base/builder shapes fail-closed."""
import pytest

from src.pipelines.base import (
    Pipeline, PipelineContext, PipelineError, PipelineHooks,
    PipelineResult, PipelineStage, PipelineStatus,
    validate_text_encoding,
)
from src.pipelines.builder import PipelineBuilder


class _S(PipelineStage):
    def process(self, data, context):
        return data


class _Boom(PipelineStage):
    def process(self, data, context):
        raise RuntimeError("token SECRET123")


def test_names_judged_no_container_or_huge():
    assert Pipeline(name={"api_key": "SECRET"}).name == "pipeline"
    assert Pipeline(name="x" * 100000).name == "pipeline"
    assert _S({"k": "SECRET"}).name == "_S"
    assert PipelineBuilder(name={"k": "SECRET"}).name == "pipeline"
    assert "SECRET" not in repr(_S({"k": "SECRET"}))


def test_failed_add_stage_leaves_nothing_registered():
    p = Pipeline()
    p.add_stage(_S("a"))
    with pytest.raises(ValueError):
        p.add_stage(_S("b"), after=["a", "nope"])
    assert list(p._nodes) == ["a"]
    assert p._nodes["a"].successors == []
    with pytest.raises(ValueError):
        p.add_stage(_S("c"), after="a")  # bare string, no char-split
    assert list(p._nodes) == ["a"]
    with pytest.raises(ValueError):
        p.add_stage(_S("d"), node_id=["SECRET"])
    with pytest.raises(ValueError):
        p.add_stage("not-a-stage")
    assert list(p._nodes) == ["a"]


def test_connect_judged_and_deduped():
    p = Pipeline()
    p.add_stage(_S("a")); p.add_stage(_S("b"))
    p.connect("a", "b"); p.connect("a", "b")
    assert p._nodes["a"].successors == ["b"]
    assert p._nodes["b"].predecessors == ["a"]
    with pytest.raises(ValueError):
        p.connect(["SECRET"], "a")
    with pytest.raises(ValueError):
        p.connect("a", "a")


def test_hooks_judged():
    h = PipelineHooks()
    with pytest.raises(ValueError):
        h.register(["SECRET"], lambda: None)
    with pytest.raises(ValueError):
        h.register("on_start", "SECRET")
    assert h.unregister(["SECRET"], lambda: None) is False
    h.fire(["SECRET"])  # no crash


def test_result_no_fake_success():
    ctx = PipelineContext()
    assert PipelineResult(PipelineStatus.COMPLETED, ctx,
                          error_count=False).success is False
    r = PipelineResult(PipelineStatus.COMPLETED, ctx, error_count=-1)
    assert r.success is False and r.failed is True
    r2 = PipelineResult("completed", ctx, error_count=0)
    assert r2.success is False and r2.failed is True
    assert PipelineResult(PipelineStatus.COMPLETED, ctx,
                          error_count=0).success is True


def test_context_tampered_shapes_safe():
    c = PipelineContext(metadata="SECRET", variables=["SECRET"],
                        stage_history="abc", warnings=[{"k": "SECRET"}],
                        started_at="SECRET")
    assert c.metadata == {} and c.variables == {}
    assert c.stage_history == [] and c.warnings == []
    assert c.elapsed >= 0
    c.mark_stage({"k": "SECRET"})
    c.add_warning({"k": "SECRET"})
    assert c.stage_history == [] and c.warnings == []
    assert "SECRET" not in repr(c)


def test_error_and_encoding_no_secret_echo():
    err = PipelineError({"k": "SECRET"}, stage_name={"k": "SECRET2"})
    assert "SECRET" not in str(err)
    with pytest.raises(PipelineError) as ei:
        validate_text_encoding({"k": "SECRET"}, "s")
    assert "SECRET" not in str(ei.value)
    with pytest.raises(PipelineError) as ei2:
        _Boom("b")(1, PipelineContext())
    assert "SECRET123" not in str(ei2.value)
    assert "RuntimeError" in str(ei2.value)


def test_from_stages_bare_string_refused_and_run_ok():
    with pytest.raises(ValueError):
        Pipeline.from_stages("abc")
    p = Pipeline.from_stages([_S("a"), _S("b")], name="ok")
    assert p.run(1).success is True
