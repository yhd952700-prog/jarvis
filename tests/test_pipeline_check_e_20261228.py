"""Pipeline-check-e residual shapes (2026-12-28).

Entity/reserved identities, diacritic/separator second nodes,
tampered stage name riding hooks, context-free fake success,
raw validation reports and unbounded config param values.
Probe first (temp only), all proven before the fix.
"""
import pytest

from src.common.pipeline_value import (
    pipeline_config_or_none, pipeline_node_id_or_none)
from src.pipelines.base import (
    Pipeline, PipelineContext, PipelineError, PipelineResult,
    PipelineStage, PipelineStatus)
from src.pipelines.validation import ValidationIssue, ValidationReport


class _S(PipelineStage):
    def __init__(self, name, fn=None):
        super().__init__(name=name)
        self._fn = fn

    def process(self, data, context):
        return self._fn(data, context) if self._fn else data


def test_entity_reserved_injection_identities_refuse():
    for bad in ("a&#108;ice", "alice&#58;ads", "alice&amp;bob",
                "null", "none", "undefined", "nan", "n.u.l.l",
                "global legacy", "global-legacy", "unassigned",
                "alice;bob", "alice|bob", "alice<bob", "alice>bob"):
        assert pipeline_node_id_or_none(bad) is None, bad
    for good in ("alice", "café", "llama3:8b", "source.memory",
                 "my pipeline", "alice-bob", "__merge_key__"):
        assert pipeline_node_id_or_none(good) == good, good


def test_diacritic_separator_second_identity():
    pipe = Pipeline("p")
    pipe.add_stage(_S("alice"))
    with pytest.raises(ValueError):
        pipe.add_stage(_S("álice"))
    pipe.add_stage(_S("bob"), after=["álice"])  # ref resolves
    assert list(pipe._nodes) == ["alice", "bob"]
    pipe2 = Pipeline("p")
    pipe2.add_stage(_S("alice-bob"))
    with pytest.raises(ValueError):
        pipe2.add_stage(_S("alice_bob"))
    ctx = PipelineContext()
    ctx.set_variable("alice", 1)
    ctx.set_variable("álice", 2)
    assert ctx.variables == {"alice": 2}
    assert ctx.get_variable("ALICE") == 2


def test_tampered_stage_name_and_cleared_errors():
    seen = []
    pipe = Pipeline.from_stages([_S("alice")])
    pipe._nodes["alice"].stage.name = "sk-1234567890abcdef"
    pipe.hooks.on_stage_start(lambda name, ctx: seen.append(name))
    result = pipe.run(1)
    assert result.success
    assert seen == ["alice"]

    def clear(data, ctx):
        ctx.add_error(PipelineError("boom"))
        ctx.errors.clear()
        return data

    result = Pipeline.from_stages([_S("a", clear)]).run(1)
    assert not result.success
    assert result.error_count >= 1


def test_result_without_real_context_never_success():
    for ctx in (None, "x", {}):
        result = PipelineResult(
            status=PipelineStatus.COMPLETED, context=ctx,
            stages_completed=1, total_stages=1)
        assert not result.success


def test_validation_report_judged():
    report = ValidationReport()
    report.add_error(
        "api_key", "bad sk-1234567890abcdef",
        value="sk-1234567890abcdef",
        validator="sk-1234567890abcdef")
    issue = report.errors[0]
    assert "sk-" not in issue.message
    assert issue.value is None
    assert "sk-" not in issue.validator
    assert not report.is_valid

    fake = ValidationReport(total_records=2, valid_count=999)
    assert fake.summary()["valid_count"] <= 2
    giant = ValidationReport(total_records=10 ** 400, valid_count=-5)
    assert giant.summary()["total_records"] == 0
    assert giant.summary()["valid_count"] == 0

    tampered = ValidationReport()
    tampered.errors = ""
    assert not tampered.is_valid
    assert tampered.error_count >= 1
    tampered.errors = None
    assert not tampered.is_valid

    capped = ValidationReport()
    for _ in range(20000):
        capped.add_error("f", "m")
    assert len(capped.errors) <= 10000

    direct = ValidationIssue(
        severity="error", field="f",
        message="sk-1234567890abcdef", record_index=10 ** 400,
        value={"api_key": "sk-1234567890abcdef"})
    assert "sk-" not in direct.message
    assert direct.record_index == -1
    assert direct.value is None

    left, right = ValidationReport(), ValidationReport()
    right.add_error("f", "m", value={"x": [1]})
    left.merge(right)
    left.errors[0].value["x"].append(2)
    assert right.errors[0].value == {"x": [1]}


def test_config_param_values_bounded_judged():
    def cfg(value):
        return {"name": "p", "stages": [
            {"type": "source.memory", "data": value}]}

    assert pipeline_config_or_none(cfg(10 ** 400)) is None
    assert pipeline_config_or_none(cfg(float("nan"))) is None
    assert pipeline_config_or_none(cfg(float("inf"))) is None
    assert pipeline_config_or_none(cfg("x" * 2000000)) is None

    class EvilStr(str):
        pass

    assert pipeline_config_or_none(cfg(EvilStr("x"))) is None
    deep = current = []
    for _ in range(60):
        nxt = []
        current.append(nxt)
        current = nxt
    assert pipeline_config_or_none(cfg(deep)) is None
    # Legit records / scalars keep.
    assert pipeline_config_or_none(
        cfg([{"x": 1, "name": "café"}])) is not None
    assert pipeline_config_or_none(cfg(-0.0))[1][0][1]["data"] == 0.0
