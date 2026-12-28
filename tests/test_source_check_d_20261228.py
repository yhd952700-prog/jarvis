"""Source-check-d guards: residual source shapes.

Probe-proven (temp dirs only): URL credentials / shadow hosts /
encoded traversal / split-secret paths rode, percent-encoded
path traversal rode, header-name injection shapes rode, deep
records fell back to the shared original dict, JSON duplicate
keys last-won with NaN/Infinity and giant-int bare crashes,
txt giant lines unbounded and csv giant fields bare-crashed,
tampered File/API config bare-crashed, DB tuple rows carried
evil/-0.0/giant values with URI connection strings and container
params, Memory evil list hooks ran.  Judgement stays in
pipeline_value; callers store judged values.
"""
import os

import pytest

from src.common import pipeline_value as pv
from src.pipelines.base import PipelineError
from src.pipelines.sources import (
    APISource, DatabaseSource, FileSource, MemorySource)

SPLIT = "s.k-" + "A" * 24


def test_source_url_credentials_shadow_host_encoded():
    for bad in (
            "https://user:secretpass@example.com/x",
            "https://user@example.com/x",
            "https://exa_mple.com/x",
            "https://0x7f000001/x",
            "https://2130706433/x",
            "https://0177.0.0.1/x",
            "https://127.1/x",
            "https://-bad.example.com/x",
            "https://example.com/%2e%2e%2fetc",
            "https://example.com/a%2fb",
            "https://example.com/%252e%252e%252fetc",
            "https://example.com/" + SPLIT,
            "https://example.com/x#" + SPLIT):
        assert pv.source_url_or_none(bad) is None, bad
    # Canonical identity: case / trailing dot / default port fold.
    assert pv.source_url_or_none(
        "https://EXAMPLE.com.:443/X") == "https://example.com/X"
    assert pv.source_url_or_none(
        "http://localhost:8000/x") == "http://localhost:8000/x"
    assert pv.source_url_or_none(
        "https://127.0.0.1:8443/x") == "https://127.0.0.1:8443/x"
    assert pv.source_url_or_none(
        "https://example.com/caf%C3%A9?q=1") is not None


def test_source_path_encoded_and_header_name():
    for bad in ("/tmp/%2e%2e/etc/passwd", "/tmp/a%2fb",
                "/tmp/%252e%252e/x", "/tmp/" + SPLIT):
        assert pv.pipeline_path_or_none(bad) is None, bad
    assert pv.pipeline_path_or_none("/tmp/café data.txt") is not None
    assert pv.source_headers_or_none({"X Bad": "v"}) is None
    assert pv.source_headers_or_none({"X:evil": "v"}) is None
    assert pv.source_headers_or_none(
        {"X-Trace-Id": "abc"}) == {"X-Trace-Id": "abc"}


def test_deep_record_never_shared_original():
    deep = {}
    cur = deep
    for _ in range(40):
        cur["a"] = {}
        cur = cur["a"]
    cur["v"] = 1
    out = pv.pipeline_record_or_value(deep)
    assert out.get("value") is not deep
    assert out == {"value": None}


def test_file_json_strict_and_bounded_lines(tmp_path):
    p = tmp_path / "x.json"
    p.write_text('[{"a":1,"a":2}]')
    with pytest.raises(PipelineError):
        FileSource(str(p)).read()
    p.write_text('[{"a":NaN}]')
    with pytest.raises(PipelineError):
        FileSource(str(p)).read()
    p.write_text('[{"a":' + "9" * 5000 + "}]")
    with pytest.raises(PipelineError):
        FileSource(str(p)).read()
    p2 = tmp_path / "x.jsonl"
    p2.write_text('{"a":1,"a":2}\n')
    # Bad jsonl lines count as errors, never last-wins records.
    assert FileSource(str(p2)).read() == []
    p3 = tmp_path / "x.txt"
    p3.write_text("x" * 1_000_001 + "\n")
    with pytest.raises(PipelineError):
        FileSource(str(p3)).read()
    p4 = tmp_path / "x.csv"
    p4.write_text("a,b\n" + "x" * 200_000 + ",2\n")
    with pytest.raises(PipelineError):
        FileSource(str(p4)).read()
    # Tampered config fails closed, never bare TypeError.
    fs = FileSource(str(p4))
    fs.csv_delimiter = "::"
    with pytest.raises(PipelineError):
        fs.read()


class _Cursor:
    description = [("a",), ("b",), ("c",)]

    def execute(self, query, params):
        pass

    def __iter__(self):
        return iter([("x", -0.0, 3)])

    def close(self):
        pass


class _Conn:
    def cursor(self):
        return _Cursor()

    def close(self):
        pass


def test_database_tuple_params_connection():
    rows = DatabaseSource(
        "select 1", connection_factory=_Conn).read()
    assert rows == [{"a": "x", "b": 0.0, "c": 3}]
    assert rows[0]["b"] == 0.0
    assert str(rows[0]["b"]) == "0.0"
    with pytest.raises(PipelineError):
        DatabaseSource(
            "select 1",
            connection_string="file:/tmp/x.db?mode=rwc")
    with pytest.raises(PipelineError):
        DatabaseSource(
            "select :a", connection_factory=_Conn,
            params={"a": {"x": 1}})
    with pytest.raises(PipelineError):
        DatabaseSource(
            "select :a", connection_factory=_Conn,
            params={"a": SPLIT})


def test_api_params_pagination_tamper_memory_evil():
    with pytest.raises(PipelineError):
        APISource("https://example.com/x", params={"a": {"x": 1}})
    with pytest.raises(PipelineError):
        APISource("https://example.com/x", params={"a": SPLIT})
    api = APISource(
        "https://example.com/x",
        pagination={"per_page": 2, "max_pages": 2})
    api.pagination = {"per_page": "2", "max_pages": "x"}
    assert api._has_more_pages() is False

    class EvilList(list):
        def __iter__(self):  # pragma: no cover - must not run
            raise AssertionError("evil iter ran")

    with pytest.raises(PipelineError):
        MemorySource(EvilList([{"a": 1}]))
    assert MemorySource([{"a": 1}]).read() == [{"a": 1}]
    assert os.path.basename(__file__)
