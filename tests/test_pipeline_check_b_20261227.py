"""pipeline-check-b guard: source/sink residual shapes fail closed."""
import sqlite3

import pytest

from src.pipelines.base import PipelineContext, PipelineError
from src.pipelines.sinks import (APISink, ConsoleSink, DatabaseSink,
                                 FileSink, MemorySink, MultiSink)
from src.pipelines.sources import (APISource, DatabaseSource, FileSource,
                                   MemorySource, StreamSource)

S = "SECRETXYZ"


def test_batch_size_garbage_never_loops():
    for bad in (0, -1, True, "10", {"k": S}, 10 ** 9):
        with pytest.raises(PipelineError):
            MemorySource([{"a": 1}], batch_size=bad)
    assert MemorySource([{"a": 1}], batch_size=2).process(
        None, PipelineContext()) == [{"a": 1}]


def test_file_source_shapes_neutral():
    for kwargs in ({"file_path": {"k": S}},
                   {"file_path": "/tmp/x.json", "file_format": {"k": S}},
                   {"file_path": "/tmp/x.json", "json_path": {"k": S}}):
        with pytest.raises(PipelineError) as e:
            FileSource(**kwargs)
        assert S not in str(e.value)
    with pytest.raises(PipelineError) as e:
        FileSource("/tmp/x.json", file_format=S + "bad")._detect_format()
    assert S.lower() not in str(e.value).lower()
    with pytest.raises(PipelineError) as e:
        FileSource(f"/tmp/{S}.json").open()
    assert "File not found" in str(e.value) and S not in str(e.value)


def test_db_api_source_shapes():
    with pytest.raises(PipelineError):
        DatabaseSource({"k": S})
    with pytest.raises(PipelineError):
        DatabaseSource("select 1", params="ab")
    with pytest.raises(PipelineError) as e:
        DatabaseSource("q", connection_factory=S).open()
    assert S not in str(e.value)
    for kwargs in ({"url": {"k": S}}, {"url": "http://x", "method": {"k": S}},
                   {"url": "http://x", "headers": "ab"},
                   {"url": "http://x", "params": "ab"},
                   {"url": "http://x", "pagination": "ab"},
                   {"url": "http://x", "pagination": {"max_pages": "2"}},
                   {"url": "http://x", "data_key": {"k": S}}):
        with pytest.raises(PipelineError) as e:
            APISource(**kwargs)
        assert S not in str(e.value)


def test_stream_memory_records_judged():
    with pytest.raises(PipelineError):
        StreamSource("ab")
    with pytest.raises(PipelineError):
        StreamSource(123)
    assert StreamSource(iter([{"a": 1}, 2])).read() == [{"a": 1}, {"value": 2}]
    m = MemorySource(({"a": 1},))
    m.open()
    assert m.read() == [{"a": 1}]
    data = [{"a": 1}]
    m = MemorySource(data)
    m.open()
    m.read()[0]["a"] = 99
    assert data == [{"a": 1}]


def test_sink_process_records_judged():
    with pytest.raises(PipelineError):
        MemorySink().process("ab", PipelineContext())
    with pytest.raises(PipelineError):
        MemorySink(store="ab")
    store = []
    ms = MemorySink(store=store)
    ms.open()
    rec = {"a": 1}
    ms.write_batch([rec])
    rec["a"] = 99
    assert store == [{"a": 1}]


def test_file_db_sink_shapes(tmp_path):
    for kwargs in ({"file_path": {"k": S}},
                   {"file_path": str(tmp_path / "o.txt"), "mode": "x" + S},
                   {"file_path": str(tmp_path / "o.json"), "indent": S},
                   {"file_path": str(tmp_path / "o.json"),
                    "file_format": {"k": S}}):
        with pytest.raises(PipelineError) as e:
            FileSink(**kwargs)
        assert S not in str(e.value)
    sink = DatabaseSink(S + "-bad")
    assert S not in sink.name
    with pytest.raises(PipelineError) as e:
        DatabaseSink("t", batch_size="x")
    conn = sqlite3.connect(":memory:")
    conn.execute("create table t (a int)")
    d = DatabaseSink("t", connection_factory=lambda: conn)
    d.open()
    with pytest.raises(PipelineError):
        d.write_batch(["ab"])
    with pytest.raises(PipelineError):
        d.write_batch([{"a": 1}, {"a": 2, "b": 3}])


def test_api_console_multi_sink_shapes(monkeypatch):
    for kwargs in ({"url": {"k": S}}, {"url": "http://x", "method": {"k": S}},
                   {"url": "http://x", "headers": "ab"},
                   {"url": "http://x", "batch_mode": "false"},
                   {"url": "http://x", "timeout": S}):
        with pytest.raises(PipelineError) as e:
            APISink(**kwargs)
        assert S not in str(e.value)
    with pytest.raises(PipelineError):
        ConsoleSink(output_format=S)
    with pytest.raises(PipelineError):
        ConsoleSink(stream=S)
    with pytest.raises(PipelineError):
        ConsoleSink(pretty_print="false")
    with pytest.raises(PipelineError):
        MultiSink(MemorySink())
    with pytest.raises(PipelineError):
        MultiSink([], fail_fast="false")

    class Resp:
        status_code = "200"

        def raise_for_status(self):
            raise RuntimeError(S)

    import src.pipelines.sinks as sk
    monkeypatch.setattr(sk, "http_request", lambda **k: Resp())
    a = APISink("http://x")
    a.open()
    with pytest.raises(PipelineError) as e:
        a.write_batch([{"a": 1}])
    assert S not in str(e.value)


def test_multi_open_partial_closes_opened():
    opened = []

    class OSink(MemorySink):
        def open(self, c=None):
            opened.append(self.name)
            super().open(c)

        def close(self):
            opened.append("closed:" + self.name)
            super().close()

    class FSink(MemorySink):
        def open(self, c=None):
            raise RuntimeError(S)

    m = MultiSink([OSink(name="a"), FSink(name="b")], fail_fast=True)
    with pytest.raises(PipelineError) as e:
        m.open()
    assert S not in str(e.value)
    assert "closed:a" in opened and m._is_open is False
