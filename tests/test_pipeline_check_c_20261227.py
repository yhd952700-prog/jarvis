import pytest
from src.pipelines.base import (GeneratorPipelineStage, Pipeline,
    PipelineContext, PipelineError, PipelineResult, PipelineStage,
    PipelineStatus)

class S(PipelineStage):
    def __init__(self, n="a"):
        super().__init__(n)
    def process(self, data, ctx):
        return data

def test_result_consistency():
    ctx = PipelineContext()
    r = PipelineResult(status=PipelineStatus.COMPLETED, context=ctx,
                       stages_completed=5, total_stages=2)
    assert not r.success and r.failed
    r = PipelineResult(status=PipelineStatus.COMPLETED, context=ctx,
                       stages_completed=0, total_stages=2)
    assert not r.success
    ctx2 = PipelineContext(); ctx2.add_error(PipelineError("x"))
    ctx2.add_warning("w")
    r = PipelineResult(status=PipelineStatus.COMPLETED, context=ctx2,
                       error_count=0, warning_count=0)
    assert r.error_count == 1 and r.warning_count == 1
    assert not r.success
    r = PipelineResult(status=PipelineStatus.COMPLETED, context=ctx)
    r.error_count = False
    assert not r.success and r.failed
    r = PipelineResult(status=PipelineStatus.RUNNING, context=ctx)
    assert not r.success and r.failed

def test_context_maps_and_history():
    class Evil(dict):
        def get(self, k, d=None):
            raise AssertionError("hook ran")
    c = PipelineContext(variables=Evil(a=1), metadata=Evil(b=2),
                        stage_history=["a", "a", "b"])
    assert type(c.variables) is dict and c.get_variable("a") == 1
    assert type(c.metadata) is dict
    assert c.stage_history == ["a", "a", "b"]
    c = PipelineContext(variables={"ａ": 1})
    assert c.get_variable("a") == 1

def test_generator_honest_status():
    class G(GeneratorPipelineStage):
        def process_stream(self, data, ctx):
            yield 1
            raise RuntimeError("secret-text")
    g = G("g"); ctx = PipelineContext()
    out = g(None, ctx)
    assert g.status != PipelineStatus.COMPLETED
    assert ctx.stage_history == []
    with pytest.raises(PipelineError) as ei:
        list(out)
    assert "secret-text" not in str(ei.value)
    assert g.status == PipelineStatus.FAILED
    class G2(GeneratorPipelineStage):
        def process_stream(self, data, ctx):
            yield 1; yield 2
    g2 = G2("g2"); ctx2 = PipelineContext()
    assert list(g2(None, ctx2)) == [1, 2]
    assert g2.status == PipelineStatus.COMPLETED
    assert ctx2.stage_history == ["g2"]

def test_ghost_refs_fail_closed():
    p = Pipeline(); p.add_stage(S("a")); p.add_stage(S("b"), after=["a"])
    p._nodes["b"].predecessors = ["ghost"]
    with pytest.raises(ValueError):
        p.topological_order()
    r = p.run(1)
    assert not r.success and r.failed
    p = Pipeline(); p.add_stage(S("a")); p._exit_points = ["ghost"]
    r = p.run(1)
    assert r.success and r.output == 1

def test_tampered_edges():
    p = Pipeline(); p.add_stage(S("a")); p.add_stage(S("b"))
    p._nodes["a"].successors = "b"
    with pytest.raises(ValueError):
        p.connect("a", "b")
