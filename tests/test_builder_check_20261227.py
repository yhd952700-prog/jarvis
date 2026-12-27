"""builder-check guards: PipelineBuilder residual shapes fail closed."""
import json

import pytest

from src.pipelines.builder import PipelineBuilder
from src.pipelines.sources import MemorySource
from src.pipelines.transforms import MapTransform

SECRET = "SECRETXYZ"


def base():
    return PipelineBuilder("p").source(MemorySource(data=[{"a": 1}]))


def mt(field="b", value=2):
    return MapTransform(add_field=field, value_func=lambda r: value)


def test_branch_merge_names_judged():
    with pytest.raises(ValueError) as e:
        base().branch({"api_key": SECRET})
    assert SECRET not in str(e.value)
    b = base()
    b.branch("br").transform(mt()).end()
    with pytest.raises(ValueError) as e:
        b.merge({"api_key": SECRET})
    assert SECRET not in str(e.value)
    # failed merge leaves pending intact, valid merge still works
    assert b.merge("m").build().stage_count == 3
    with pytest.raises(ValueError):
        base().branch("x" * 100000)


def test_branch_end_dedup_and_merge_into_judged():
    b = base()
    br = b.branch("br").transform(mt())
    with pytest.raises(ValueError) as e:
        br.end(merge_into={"api_key": SECRET})
    assert SECRET not in str(e.value)
    br.end()
    br.end()
    assert len(b._pending_merges) == 1


def test_conditional_judged():
    with pytest.raises(ValueError):
        base().if_then_else("false", [mt()])
    with pytest.raises(ValueError):
        base().if_then_else(lambda d: True, "abc")
    with pytest.raises(ValueError) as e:
        base().if_then_else(lambda d: True, [mt()],
                            name={"api_key": SECRET})
    assert SECRET not in str(e.value)
    # "false" condition result must not select then-branch
    out = (base().if_then_else(lambda d: "false", [mt("b", 2)],
                               [mt("c", 3)]).build().run().output)
    assert out == [{"a": 1, "c": 3}]


def test_parallel_atomic_and_judged():
    b = base()
    before = b._pipeline.stage_count
    with pytest.raises(ValueError) as e:
        b.parallel([mt(), {"api_key": SECRET}])
    assert SECRET not in str(e.value)
    assert b._pipeline.stage_count == before  # nothing partial
    with pytest.raises(ValueError):
        base().parallel("abc")
    with pytest.raises(ValueError):
        base().parallel([])
    with pytest.raises(ValueError) as e:
        base().parallel([mt()], name={"api_key": SECRET})
    assert SECRET not in str(e.value)


def test_from_config_judged_no_echo():
    for cfg in ("abc", {"stages": "abc"}, {"stages": [SECRET]},
                {"stages": [{"type": SECRET}]},
                {"stages": [{"type": "source.memory", "data": [],
                             "api_key": SECRET}]},
                {"stages": [{"type": "sink.console"}] * 1001}):
        with pytest.raises(ValueError) as e:
            PipelineBuilder.from_config(cfg)
        assert SECRET not in str(e.value)
        assert "api_key" not in str(e.value)


def test_from_files_judged_bounded(tmp_path):
    with pytest.raises(ValueError) as e:
        PipelineBuilder.from_json_file({"api_key": SECRET})
    assert SECRET not in str(e.value)
    p = tmp_path / "c.json"
    p.write_text(json.dumps([SECRET]))
    with pytest.raises(ValueError) as e:
        PipelineBuilder.from_json_file(str(p))
    assert SECRET not in str(e.value)
    p.write_text("x" * (1024 * 1024 + 1))
    with pytest.raises(ValueError):
        PipelineBuilder.from_json_file(str(p))
    y = tmp_path / "c.yaml"
    y.write_text("- " + SECRET + "\n")
    with pytest.raises(ValueError) as e:
        PipelineBuilder.from_yaml_file(str(y))
    assert SECRET not in str(e.value)


def test_stage_name_tampered_and_build_snapshot():
    s = mt()
    s.name = {"api_key": SECRET}
    with pytest.raises(ValueError) as e:
        base().transform(s)
    assert SECRET not in str(e.value)
    b = base()
    built = b.build()
    count = built.stage_count
    b.transform(mt())
    assert built.stage_count == count  # built pipeline not mutated
