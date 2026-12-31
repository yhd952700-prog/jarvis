"""eval-check-c guards: knowledge retrieval evaluation residual shapes."""
import pytest

from src.knowledge import evaluation as ev
from src.knowledge.abstention import AbstentionConfig
from src.knowledge.embedding import EmbeddingUnavailableError

SECRET = {"api_key": "sk-secret123"}


def _row(**over):
    row = {
        "query": "q", "category": "fact", "relevant": ["kb-001"],
        "raw_ranked": ["kb-001"], "top_score": 0.9,
        "runner_up_score": 0.1, "lexical_candidates": 1,
        "answer_marker": None, "marker_in_top5": None, "mode": "x",
    }
    row.update(over)
    return row


def test_provider_shapes_fail_closed_neutral():
    for bad in (SECRET, True, 123, "x" * 5000):
        with pytest.raises(EmbeddingUnavailableError) as exc:
            ev.build_provider(bad)
        assert "sk-secret123" not in str(exc.value)
        assert len(str(exc.value)) < 300
    with pytest.raises(Exception) as exc:
        ev.build_provider("ollama", base_url=SECRET)
    assert "sk-secret123" not in str(exc.value)
    with pytest.raises(Exception):
        ev.build_provider("openai", api_key=SECRET)
    # credential-bearing URL never rides into the report note
    with pytest.raises(Exception) as exc:
        ev.build_provider(
            "openai",
            base_url="https://user:sk-secret123@evil.example/v1",
            api_key="sk-real")
    assert "sk-secret123" not in str(exc.value)
    assert ev.build_provider("hashing").key == "hashing"
    assert ev.build_provider(None).key == "hashing"


def test_probe_ollama_judged_and_bounded(monkeypatch):
    assert ev.probe_ollama("file:///tmp", timeout=1) is None
    assert ev.probe_ollama(SECRET) is None
    assert ev.probe_ollama("http://127.0.0.1:9", timeout="x") is None

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n=-1):
            body = (b'{"models":[{"name":{"api_key":"sk-secret123"}},'
                    b'{"name":123},{"name":"m1"}]}')
            return body if n < 0 else body[:n]

    monkeypatch.setattr(ev.urllib.request, "urlopen",
                        lambda url, timeout=None: Resp())
    assert ev.probe_ollama("http://127.0.0.1:11434") == ["m1"]


def test_ranked_signals_derive_judged():
    assert ev._ranked_doc_ids([
        {"metadata": SECRET}, {"doc_id": SECRET}, "x", None,
        {"metadata": {"document_id": "kb-1"}},
        {"doc_id": "kb-2#chunk"},
    ]) == ["kb-1", "kb-2"]
    assert ev._ranked_doc_ids("abc") == []
    sig = ev._signals_from_retrieval({
        "top_score": "nan", "runner_up_score": True,
        "lexical_candidates": -5})
    assert sig == {"top_score": None, "runner_up_score": None,
                   "lexical_candidates": 0}
    sig = ev._signals_from_retrieval({"top_score": SECRET,
                                      "lexical_candidates": SECRET})
    assert sig["top_score"] is None and sig["lexical_candidates"] == 0
    derived = ev._derive_row(
        _row(relevant="kb-001", raw_ranked="kb-001",
             answer_marker="m", marker_in_top5="false"),
        AbstentionConfig())
    assert derived["relevant"] == ["kb-001"]
    assert derived["ranked"] == ["kb-001"]
    assert derived["marker_hit@5"] == 0.0
    nan_row = ev._derive_row(_row(top_score=float("nan")),
                             AbstentionConfig())
    assert nan_row["abstained"] is True and nan_row["ranked"] == []


def test_summarize_and_sweep_no_fake_numbers():
    summary = ev._summarize([{
        "marker_hit@5": float("nan"), "relevant": ["a"],
        "category": "fact", "recall@5": float("nan"),
        "recall@10": 9, "reciprocal_rank": -3, "returned": 1,
        "abstained": "false"}])
    metrics = summary["metrics"]
    assert metrics["recall@5"] == 0.0
    assert metrics["recall@10"] == 0.0
    assert metrics["mrr"] == 0.0
    assert metrics["false_abstention_count"] == 0
    empty = ev.sweep_thresholds([])
    assert empty["recommended"] is None and empty["evaluated"] == 0
    with pytest.raises(ValueError):
        ev.sweep_thresholds([], min_top_values=[float("nan")])
    derived = ev._derive_row(_row(), AbstentionConfig())
    sweep = ev.sweep_thresholds([derived], calibrated_for=SECRET)
    env = sweep["recommended"]["env"]
    assert "sk-secret123" not in repr(env)


def test_comparison_expand_baseline_judged():
    table = ev.comparison_table([{
        "provider": "a\nFAKE", "model": SECRET,
        "metrics": {"answerable_recall@5": float("nan")},
        "status": "ok"}])
    assert "FAKE" not in table.splitlines()[2]
    assert "sk-secret123" not in table and "nan" not in table
    assert ev._expand_providers("hashing", {}) == ["hashing"]
    assert ev._expand_providers(
        ["all"], {"local": {"available": "false"},
                  "ollama": {"available": True},
                  "openai": {"available": []}}) == ["hashing", "ollama"]
    assert ev._expand_providers([SECRET], {}) == ["hashing"]
    with pytest.raises(ValueError):
        ev.baseline_report({"metrics": {}, "embedder": {},
                            "rows": [], "config": {}, "per_category": {}})
    with pytest.raises(ValueError):
        ev.baseline_report({
            "metrics": {k: float("nan") for k in ev.BASELINE},
            "embedder": {"name": "hashing"}, "rows": [],
            "config": {}, "per_category": {}})
    identity = ev._embedder_identity(type(
        "E", (), {"name": SECRET, "model": "x" * 5000,
                  "dimensions": -1})())
    assert "sk-secret123" not in repr(identity)
    assert identity["dimensions"] is None
