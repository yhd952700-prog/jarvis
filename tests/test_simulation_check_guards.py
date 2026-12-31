"""Simulation-check guards (20261226): simulated providers judge shapes,
label fabrication, never claim healthy/every capability."""
import pytest

from src.providers.mock import MockRiskAssessmentProvider


def test_mock_chat_shapes_and_label():
    m = MockRiskAssessmentProvider()
    out = m.chat([{"role": "user", "content": "hi there"}])
    assert out["simulated"] is True
    assert out["choices"][0]["message"]["content"] == "hi there"
    for bad in ("hello", {"content": "hi"}, [{"content": ["x"]}],
                [{"content": "hi"}] * 300, []):
        with pytest.raises(ValueError):
            m.chat(bad)
    with pytest.raises(ValueError):
        m.chat([{"content": "hi"}], temperature=float("nan"))
    with pytest.raises(ValueError):
        m.chat([{"content": "hi"}], max_tokens=True)


def test_mock_generate_embeddings_shapes():
    m = MockRiskAssessmentProvider()
    assert m.generate("a b")["simulated"] is True
    with pytest.raises(ValueError):
        m.generate(["a b"])
    emb = m.embeddings(["a", "b", "c"], dimension=4)
    assert [d["index"] for d in emb["data"]] == [0, 1, 2]
    assert all(d["embedding"] == [0.0] * 4 for d in emb["data"])
    for bad_dim in ("x", True, -5, 0, 10**9):
        with pytest.raises(ValueError):
            m.embeddings(["a"], dimension=bad_dim)
    with pytest.raises(ValueError):
        m.embeddings("abc")
    with pytest.raises(ValueError):
        m.embeddings([["a"]])


def test_mock_capability_and_health_honesty():
    m = MockRiskAssessmentProvider()
    assert m.supports("chat") is True
    assert m.supports("nope") is False
    assert m.supports(["chat"]) is False
    assert m.supports("") is False
    health = m.health_check()
    assert health["status"] == "simulated" and health["simulated"] is True


def test_stub_provider_shapes(monkeypatch):
    from src.providers.openai import OpenAIStubProvider
    monkeypatch.setenv("JARVIS_ALLOW_SIMULATED_EXECUTION", "1")
    p = OpenAIStubProvider()
    with pytest.raises(ValueError):
        p.chat("hello")
    with pytest.raises(ValueError):
        p.generate(["a"])
    with pytest.raises(ValueError):
        p.embeddings(["a"], dimension="x")
    emb = p.embeddings(["a", "b"], dimension=2)
    assert len(emb["data"]) == 2 and emb["simulated"] is True
    assert p.supports(["chat"]) is False
