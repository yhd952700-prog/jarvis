"""sink-check guards: data sink residual shapes fail closed."""
import pytest
from src.pipelines.base import PipelineError
from src.pipelines.sinks import (APISink, ConsoleSink, DatabaseSink,
                                 FileSink, MemorySink, MultiSink)
SECRET = "SECRETXYZ"

def test_api_sink_url_and_headers_judged():
    with pytest.raises(PipelineError):
        APISink("file:///etc/passwd")
    with pytest.raises(PipelineError):
        APISink("https://x.example", headers={"A": {"k": SECRET}})
    sink = APISink("https://x.example")
    sink.open(); sink.batch_mode = "false"
    with pytest.raises(PipelineError):
        sink.write_batch([{"a": 1}])

def test_memory_sink_deep_copy_and_data_copy():
    store = []
    sink = MemorySink(store); sink.open()
    record = {"a": {"b": 1}}
    sink.write_batch([record]); record["a"]["b"] = 99
    assert store == [{"a": {"b": 1}}]
    sink.data.append({"x": 1})
    assert store == [{"a": {"b": 1}}]
    with pytest.raises(PipelineError):
        sink.write_batch("abc")

def test_multi_sink_no_fake_success():
    with pytest.raises(PipelineError):
        MultiSink([])
    class Bad(MemorySink):
        def write_batch(self, records, context=None):
            raise RuntimeError(SECRET)
    sink = MultiSink([Bad()]); sink.open()
    with pytest.raises(PipelineError) as exc:
        sink.write_batch([{"a": 1}])
    assert SECRET not in str(exc.value)
    sink2 = MultiSink([MemorySink()]); sink2.sinks = "abc"
    with pytest.raises(PipelineError):
        sink2.open()

def test_file_sink_atomic_and_neutral(tmp_path):
    path = tmp_path / "o.txt"
    sink = FileSink(str(path)); sink.open()
    with pytest.raises(PipelineError) as exc:
        sink.write_batch([{"content": {"k": SECRET}}])
    assert SECRET not in str(exc.value); sink.close()
    assert path.read_text() == ""
    path2 = tmp_path / "o.jsonl"
    sink2 = FileSink(str(path2)); sink2.open()
    with pytest.raises(PipelineError):
        sink2.write_batch([{"a": 1}, {"b": object()}])
    sink2.close(); assert path2.read_text() == ""
    sink3 = FileSink(str(path)); sink3.mode = "x"
    with pytest.raises(PipelineError):
        sink3.open()
    with pytest.raises(PipelineError):
        FileSink(str(tmp_path)).open()
    sink4 = FileSink(str(tmp_path / "o3.txt")); sink4.open()
    with pytest.raises(PipelineError):
        sink4.write_batch("abc")
    sink4.close()

def test_database_sink_neutral_and_table_judged():
    def bad_factory():
        raise RuntimeError(SECRET)
    sink = DatabaseSink("t", connection_factory=bad_factory)
    with pytest.raises(PipelineError) as exc:
        sink.open()
    assert SECRET not in str(exc.value)
    bad = DatabaseSink("t;DROP", connection_string=":memory:")
    bad.open()
    with pytest.raises(PipelineError):
        bad.write_batch([{"a": 1}])
    bad.close()
    class Evil:
        def __str__(self): return SECRET
    evil = DatabaseSink(Evil(), connection_string=":memory:")
    evil.open()
    with pytest.raises(PipelineError) as exc2:
        evil.write_batch([{"a": 1}])
    assert SECRET not in str(exc2.value)
    evil.close()

def test_console_and_process_context_judged(capsys):
    sink = ConsoleSink(); sink.open(); sink.output_format = "evil"
    with pytest.raises(PipelineError):
        sink.write_batch([{"k": SECRET}])
    assert SECRET not in capsys.readouterr().out
    sink2 = ConsoleSink(); sink2.open()
    with pytest.raises(PipelineError):
        sink2.write_batch([{"b": object()}])
    memory = MemorySink()
    with pytest.raises(PipelineError):
        memory.process([{"a": 1}], object())
    assert memory.data == []
