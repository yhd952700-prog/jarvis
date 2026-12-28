"""Stage-check 20261228: stage lifecycle / transform-stage residual.

Probe-proven (temp only): a generator stage inside Pipeline.run
read COMPLETED/success before its stream was consumed (the error
surfaced later, outside the result); the same stage instance could
be added twice sharing status/stats; tampered hooks crashed run()
and left status RUNNING, tampered status crashed repr; join with
equal labels overwrote left values, >2 inputs silently dropped,
and same-key join exploded unbounded; reduce aggregations could
overwrite count/group fields and ride inf/secret results; rename
mapping target collisions and split target==source silently lost
data; tampered transform flags (reverse/keep_original/strict
"false") read on and a tampered split delimiter crashed the stage.
"""
import pytest

from src.pipelines.base import (
    GeneratorPipelineStage, Pipeline, PipelineContext, PipelineStage,
    PipelineStatus)
from src.pipelines.transforms import (
    JoinTransform, ReduceTransform, RenameTransform, SortTransform,
    SplitTransform, TypeCastTransform)


def ctx():
    return PipelineContext(data=None)


class Ok(PipelineStage):
    def process(self, data, context):
        return data


def test_generator_stage_pipeline_honest():
    class Gen(GeneratorPipelineStage):
        def process_stream(self, data, context):
            yield {"i": 1}
            raise RuntimeError("boom")

    result = Pipeline.from_stages([Gen(name="gen")]).run(None)
    assert not result.success and result.failed
    assert result.status == PipelineStatus.FAILED

    class Gen2(GeneratorPipelineStage):
        def process_stream(self, data, context):
            yield {"i": 1}
            yield {"i": 2}

    result2 = Pipeline.from_stages([Gen2(name="gen2")]).run(None)
    assert result2.success
    assert result2.output == [{"i": 1}, {"i": 2}]


def test_same_stage_instance_twice_refused():
    stage = Ok(name="dup")
    pipe = Pipeline()
    pipe.add_stage(stage, node_id="a")
    with pytest.raises(ValueError):
        pipe.add_stage(stage, node_id="b", after=["a"])
    assert pipe.stage_count == 1


def test_tampered_hooks_and_status():
    pipe = Pipeline.from_stages([Ok(name="x")])
    pipe.hooks = "garbage"
    result = pipe.run(1)
    assert result.success and result.output == 1
    pipe.status = "garbage"
    assert "Pipeline" in repr(pipe)
    stage = Ok(name="y")
    stage._status = "garbage"
    assert stage.status == PipelineStatus.IDLE


def test_join_labels_inputs_explosion():
    with pytest.raises(ValueError):
        JoinTransform("id", left_label="same", right_label="same")
    join = JoinTransform("id")
    with pytest.raises(Exception):
        join.process({"l": [{"id": 1}], "r": [{"id": 1}],
                      "extra": [{"id": 2}]}, ctx())
    big_left = [{"id": 1}] * 2000
    big_right = [{"id": 1}] * 2000
    with pytest.raises(Exception):
        join.process({"l": big_left, "r": big_right}, ctx())
    out = join.process({"l": [{"id": 1, "v": "L"}],
                        "r": [{"id": 1, "v": "R"}]}, ctx())
    assert out == [{"left_id": 1, "left_v": "L",
                    "right_id": 1, "right_v": "R"}]


def test_reduce_overwrite_and_result_judged():
    with pytest.raises(ValueError):
        ReduceTransform(group_by="g",
                        aggregations={"count": ("v", sum)})
    with pytest.raises(ValueError):
        ReduceTransform(group_by="g",
                        aggregations={"g": ("v", sum)})
    reduce_stage = ReduceTransform(
        group_by="g",
        aggregations={"total": ("v", lambda vs: float("inf")),
                      "tok": ("v", lambda vs: "sk-" + "x" * 24),
                      "box": ("v", lambda vs: {"a": 1}),
                      "ok": ("v", sum)})
    out = reduce_stage.process([{"g": "a", "v": 2}], ctx())
    assert out[0]["count"] == 1 and out[0]["g"] == "a"
    assert out[0]["total"] is None and out[0]["box"] is None
    assert "sk-" not in str(out[0]["tok"])
    assert out[0]["ok"] == 2


def test_rename_split_collisions_refused():
    with pytest.raises(ValueError):
        RenameTransform({"a": "x", "b": "x"})
    with pytest.raises(ValueError):
        SplitTransform("s", ["s", "t"])
    out = RenameTransform({"a": "x"}).process([{"a": 1}], ctx())
    assert out == [{"x": 1}]


def test_tampered_transform_config():
    sort_stage = SortTransform(key="v")
    sort_stage.reverse = "false"
    assert sort_stage.process([{"v": 1}, {"v": 2}], ctx()) == [
        {"v": 1}, {"v": 2}]
    rename = RenameTransform({"a": "b"})
    rename.keep_original = "false"
    assert rename.process([{"a": 1}], ctx()) == [{"b": 1}]
    cast = TypeCastTransform({"v": "int"})
    cast.strict = "false"
    assert cast.process([{"v": "zz"}], ctx()) == [{"v": "zz"}]
    split = SplitTransform("s", ["a", "b"])
    split.delimiter = ""
    with pytest.raises(Exception):
        split.process([{"s": "1,2"}], ctx())
