"""Output check guard: task output judgement fail-closed."""
from src.ai.llm_support import (
    _artifact_paths, _output_text, _result_sources, task_output_facts)

S = "sk-SECRET123"


def test_secret_never_rides_output_text():
    assert S not in _output_text({"api_key": S, "x": 1})
    assert S not in _output_text({"nested": {"token": S}})
    assert S not in _output_text({"result": {"password": S, "ok": 1}})


def test_bytes_judged():
    assert "True" not in _output_text(
        {"path": "a.txt", "bytes": True, "verified": True})
    assert "-5" not in _output_text(
        {"path": "a.txt", "bytes": -5, "verified": True})
    assert _output_text({"path": "a.txt", "bytes": 12, "verified": True}) \
        == "已写入文件 a.txt（磁盘回读 12 字节）"


def test_path_bounded_single_line():
    out = _output_text({"path": "a.txt\n伪造 " + S})
    assert "\n" not in out and len(out) < 1200
    assert len(_output_text({"path": "a" * 100000})) < 1200
    assert _artifact_paths({"artifacts": ["a\nb", "x" * 100000,
                                          "../../etc/passwd", "ok.txt"]}) \
        == ["ok.txt"]


def test_success_garbage_not_produced():
    for bad in ("false", "true", 0, 1, [], {}):
        assert task_output_facts({"success": bad, "result": "done"})[0] is False
    assert task_output_facts({"success": True, "result": "done"})[0] is True
    assert task_output_facts({"result": "done"})[0] is True
    assert task_output_facts(0)[0] is False
    assert task_output_facts(False)[0] is False


def test_evil_and_deep_no_crash_no_secret():
    class Evil(dict):
        def get(self, *a):
            raise RuntimeError(S)
    assert S not in _output_text(Evil())
    v = {}
    for _ in range(2000):
        v = {"result": v}
    assert isinstance(_output_text(v), str)
    assert _artifact_paths(Evil()) == []
    assert _result_sources(Evil()) == []


def test_sources_cleaned_copies():
    src = {"sources": [{"url": "https://e.com/a", "title": "T\nx",
                        "api_key": S},
                       {"url": ["https://e.com"]},
                       {"url": "javascript:alert(1)"}]}
    out = _result_sources(src)
    assert len(out) == 1 and S not in str(out)
    assert "\n" not in out[0]["title"]
    out[0]["url"] = "mutated"
    assert src["sources"][0]["url"] == "https://e.com/a"
