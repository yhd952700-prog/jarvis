
import pytest

from src.common.pipeline_value import pipeline_node_id_or_none
from src.pipelines.base import (
    Pipeline, PipelineContext, PipelineError, PipelineResult,
    PipelineStage, PipelineStatus, validate_text_encoding)
from src.pipelines.builder import PipelineBuilder


class S(PipelineStage):
    def __init__(self, n="a"):
        super().__init__(n)

    def process(self, data, ctx):
        return (data or 0) + 1


def test_identity_second_spellings():
    for bad in ("agent:alice", "alice:ads", "alice::$DATA",
                "%61lice", "CON", "con.txt", "alice/bob",
                "../alice", ".alice", "alice.", "a..b",
                "-alice", "alice-", "a//b", "alice:", "a::b"):
        assert pipeline_node_id_or_none(bad) is None, bad
    for good in ("café", "my stage", "llama3:8b",
                 "source.memory", "track.1", "alice@example.com",
                 "__merge_key__", "9lives", "中文阶段"):
        assert pipeline_node_id_or_none(good) == good, good
    # A garbage stage name reads the class default, never rides.
    assert S("agent:alice").name == "S"
    with pytest.raises(ValueError):
        PipelineBuilder.from_config(
            {"name": "agent:p", "stages": []})


def test_case_shadow_duplicates():
    p = Pipeline("p")
    p.add_stage(S("Alice"))
    with pytest.raises(ValueError):
        p.add_stage(S("alice"))
    # A case-spelling ref resolves to the one canonical node.
    assert p.add_stage(S("b"), after=["ALICE"]) == "b"
    assert p.run(1).output == 3
    ctx = PipelineContext(variables={"Alice": 1, "alice": 2})
    assert ctx.get_variable("ALICE") == 1
    ctx.set_variable("aLiCe", 3)
    assert ctx.get_variable("alice") == 3
    assert len(ctx.variables) == 1
    # Config stage type case spelling is the canonical type.
    builder = PipelineBuilder.from_config(
        {"name": "p", "stages": [
            {"type": "SOURCE.MEMORY", "data": []}]})
    assert builder.build().stage_count == 1


def test_dag_edge_symmetry_tamper():
    # Successor-only edge: input wiring silently ignored it.
    p = Pipeline("p")
    p.add_stage(S("a")); p.add_stage(S("b"))
    p._nodes["a"].successors.append("b")
    assert not p.run(1).success
    # Predecessor-only edge: both read as exits.
    p = Pipeline("p")
    p.add_stage(S("a")); p.add_stage(S("b"))
    p._nodes["b"].predecessors.append("a")
    assert not p.run(1).success
    # Duplicate predecessor tamper.
    p = Pipeline("p")
    p.add_stage(S("a")); p.add_stage(S("b"), after=["a"])
    p._nodes["b"].predecessors.append("a")
    p._nodes["a"].successors.append("b")
    assert not p.run(1).success
    # Node key / node_id mismatch tamper.
    p = Pipeline("p")
    p.add_stage(S("a"))
    p._nodes["b"] = p._nodes["a"]
    assert not p.run(1).success


def test_result_context_tamper_and_context_bounds():
    ctx = PipelineContext()
    r = PipelineResult(PipelineStatus.COMPLETED, ctx,
                       error_count=0, stages_completed=1,
                       total_stages=1)
    assert r.success
    ctx.add_error(PipelineError("boom"))
    assert not r.success and r.failed
    ctx2 = PipelineContext()
    for _ in range(10050):
        ctx2.mark_stage("a")
        ctx2.add_warning("a/b error: ValueError")
        ctx2.add_error(PipelineError("x"))
    assert len(ctx2.stage_history) == 10000
    assert len(ctx2.warnings) == 10000
    assert ctx2.warnings[0] == "a/b error: ValueError"
    assert len(ctx2.errors) == 10000
    ctx3 = PipelineContext(
        variables={f"k{i}": i for i in range(10000)})
    ctx3.set_variable("overflow", 1)
    assert "overflow" not in ctx3.variables
    ctx3.set_variable("k0", 99)
    assert ctx3.get_variable("k0") == 99


def test_builder_json_strict_and_branch_merge(tmp_path):
    dup = tmp_path / "dup.json"
    dup.write_text('{"name":"a","name":"b","stages":[]}')
    with pytest.raises(ValueError):
        PipelineBuilder.from_json_file(str(dup))
    nan = tmp_path / "nan.json"
    nan.write_text(
        '{"name":"a","stages":'
        '[{"type":"source.memory","data":[NaN]}]}')
    with pytest.raises(ValueError):
        PipelineBuilder.from_json_file(str(nan))
    ok = tmp_path / "ok.json"
    ok.write_text('{"name":"a","stages":[]}')
    assert PipelineBuilder.from_json_file(str(ok)).name == "a"
    # merge_into ghost refuses; a real target really connects.
    b = PipelineBuilder("p")
    b.stage(S("a"))
    branch = b.branch("br")
    branch.validate(_validator())
    b.stage(S("join"))
    with pytest.raises(ValueError):
        branch.end(merge_into="ghost")
    branch.end(merge_into="stage_join_2")
    built = b.build()
    assert built._nodes["stage_join_2"].predecessors
    with pytest.raises(ValueError):
        branch.validate(_validator())


def _validator():
    from src.pipelines.validation import RequiredFieldsValidator
    return RequiredFieldsValidator(required_fields=["x"])


def test_encoding_data_loss_codecs():
    for bad in ("idna", "punycode", "unicode_escape",
                "raw_unicode_escape", "utf_7", "rot13", "zip"):
        with pytest.raises(PipelineError):
            validate_text_encoding(bad, "s")
    for good in ("utf-8", "UTF_8", "ｕｔｆ-8", "latin-1",
                 "gbk", "ascii", "utf-16"):
        assert validate_text_encoding(good, "s")
