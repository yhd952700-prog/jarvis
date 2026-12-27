"""source-check guard: data source residual shapes fail closed."""
import pytest

from src.pipelines.base import PipelineContext, PipelineError
from src.pipelines.sources import (
    APISource, DatabaseSource, FileSource, MemorySource, StreamSource)


def test_read_batch_size_judged_all_sources():
    m = MemorySource([{"a": 1}, {"a": 2}])
    m.open()
    for bad in (-1, 0, "1", True, 1.5):
        with pytest.raises(PipelineError):
            m.read_batch(bad)
    assert m._position == 0
    assert m.read_batch(1) == [{"a": 1}]


def test_memory_live_nested_and_garbage_data():
    data = [{"a": {"x": 1}}]
    m = MemorySource(data)
    m.open()
    batch = m.read_batch(1)
    batch[0]["a"]["x"] = 99
    data[0]["a"]["x"] = 55
    assert m._records == [{"a": {"x": 1}}]
    with pytest.raises(PipelineError):
        MemorySource("abc")
    with pytest.raises(PipelineError):
        MemorySource(iter([{"a": 1}]))


def test_stream_evil_neutral_and_close_underlying():
    class Evil:
        def __next__(self):
            raise RuntimeError("secret123")
        def __iter__(self):
            return self
    with pytest.raises(PipelineError) as exc:
        StreamSource(Evil()).read_batch(1)
    assert "secret123" not in str(exc.value)
    closed = []
    def gen():
        try:
            yield {"a": 1}
        finally:
            closed.append(1)
    s = StreamSource(gen())
    s.open()
    s.read_batch(1)
    s.close()
    assert closed == [1]


def test_file_reopen_no_leak_and_neutral_errors(tmp_path):
    p = tmp_path / "a.txt"
    p.write_text("hi\n")
    f = FileSource(str(p))
    f.open()
    first = f._file
    f.open()
    assert first.closed
    f.close()
    with pytest.raises(PipelineError):
        FileSource(str(tmp_path), file_format="txt").open()
    p2 = tmp_path / "a.zzz"
    p2.write_text("hi")
    f2 = FileSource(str(p2))
    with pytest.raises(PipelineError):
        f2.open()
    assert f2._file is None
    f3 = FileSource(str(p))
    f3.file_path = ["secret"]
    with pytest.raises(PipelineError) as exc:
        f3.open()
    assert "secret" not in str(exc.value)


def test_db_factory_and_rows_judged():
    def boom():
        raise RuntimeError("secret123")
    with pytest.raises(PipelineError) as exc:
        DatabaseSource("select 1", connection_factory=boom).open()
    assert "secret123" not in str(exc.value)
    class Cur:
        description = [("a",), ("b",)]
        def execute(self, q, p):
            pass
        def __iter__(self):
            return iter([(1, 2), "xy"])
        def close(self):
            pass
    class Conn:
        def cursor(self):
            return Cur()
        def close(self):
            pass
    dbs = DatabaseSource("select", connection_factory=lambda: Conn())
    dbs.open()
    with pytest.raises(PipelineError):
        dbs.read()


def test_api_url_headers_judged_and_pagination_truth():
    with pytest.raises(PipelineError):
        APISource("file:///etc/passwd")
    with pytest.raises(PipelineError):
        APISource("https://example.com", headers={"X": ["secret"]})
    a = APISource("https://example.com",
                  pagination={"max_pages": 100}, batch_size=2)
    a._results = [{"a": 1}]
    a._page = 1
    a._last_page_size = 1
    assert a._has_more_pages() is False
    a._results = [{"a": 1}, {"a": 2}]
    a._last_page_size = 2
    assert a._has_more_pages() is True


def test_process_tampered_batch_and_empty_loop_guard():
    m = MemorySource([{"a": 1}])
    m.batch_size = "x"
    with pytest.raises(PipelineError):
        m.process(None, PipelineContext())
