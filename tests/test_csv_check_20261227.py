"""csv-check: pipeline/report/cost CSV residual judgement."""
import pytest

from src.pipelines.base import PipelineError
from src.pipelines.sinks import FileSink
from src.pipelines.sources import FileSource


def _sink(tmp_path, records, **kw):
    path = tmp_path / "out.csv"
    sink = FileSink(file_path=str(path), file_format="csv", **kw)
    sink.open()
    try:
        sink.write_batch(records)
    finally:
        sink.close()
    return path.read_text(encoding="utf-8")


def test_sink_formula_header_cells_and_container_secret(tmp_path):
    out = _sink(tmp_path, [{"=cmd": "=2+5", "b": "@SUM(1)",
                            "c": {"api_key": "SECRET123", "ok": 1},
                            "e": "\t=x", "f": None, "g": True}])
    assert "SECRET123" not in out
    assert out.splitlines()[0].startswith("'=cmd,")
    assert "'=2+5" in out and "'@SUM(1)" in out and "'\t=x" in out
    assert '"{""ok"": 1}"' in out


def test_sink_union_fieldnames_and_late_extra_refused_no_partial(tmp_path):
    out = _sink(tmp_path, [{"a": 1}, {"a": 2, "b": 3}])
    assert out == "a,b\n1,\n2,3\n"
    path = tmp_path / "out.csv"
    sink = FileSink(file_path=str(path), file_format="csv")
    sink.open(); sink.write_batch([{"a": 1}]); sink.flush()
    before = path.read_text()
    with pytest.raises(PipelineError):
        sink.write_batch([{"a": 2, "b": 3}])
    sink.close()
    assert path.read_text() == before


def test_sink_non_dict_and_garbage_delimiter_refused(tmp_path):
    with pytest.raises(PipelineError):
        _sink(tmp_path, [{"a": 1}, "x"])
    with pytest.raises(PipelineError):
        _sink(tmp_path, [{("k",): "SECRET123"}])
    for delim in ("::", "", None, 5, "\n", '"'):
        with pytest.raises(PipelineError):
            FileSink(file_path=str(tmp_path / "x.csv"),
                     file_format="csv", csv_delimiter=delim)


def test_source_headerless_first_row_kept(tmp_path):
    path = tmp_path / "in.csv"; path.write_text("1,2\n3,4\n")
    src = FileSource(file_path=str(path), file_format="csv",
                     csv_has_header=False)
    src.open()
    assert list(src._read_csv()) == [
        {"col_1": "1", "col_2": "2"}, {"col_1": "3", "col_2": "4"}]


def test_source_dup_header_ragged_and_garbage(tmp_path):
    path = tmp_path / "in.csv"; path.write_text("a,a,\n1,2,3,4\n5\n")
    src = FileSource(file_path=str(path), file_format="csv"); src.open()
    rows = list(src._read_csv())
    assert rows[0] == {"a": "1", "a_2": "2", "col_3": "3",
                       "_extra": ["4"]}
    assert rows[1] == {"a": "5", "a_2": "", "col_3": ""}
    for delim in ("::", "", None, "\r"):
        with pytest.raises(PipelineError):
            FileSource(file_path=str(path), file_format="csv",
                       csv_delimiter=delim)
    with pytest.raises(PipelineError):
        FileSource(file_path=str(path), file_format="csv",
                   csv_has_header="false")


def test_report_csv_header_formula_and_container_secret():
    from src.data_ops.report_render import render_report
    out = render_report(
        space_id="s1", title="t", fmt="csv",
        rows=[{"=cmd": "=2+5", "b": {"api_key": "SECRET123", "ok": 1}}],
        columns=["=cmd", "b"])
    assert "SECRET123" not in out["content"]
    assert out["content"].splitlines()[0].startswith("'=cmd,")
    assert "'=2+5" in out["content"]


def test_cost_csv_delegates_sole_authority():
    import src.cost.cost_tracker as mod
    import inspect
    assert "csv_safe_cell" in inspect.getsource(mod.CostTracker.to_csv)
