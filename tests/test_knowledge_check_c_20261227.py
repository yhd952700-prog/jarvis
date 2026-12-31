"""knowledge-check-c guards: gateway context + tool residual shapes."""
import pytest

import src.knowledge.documents as documents
from src.gateway import knowledge_context as kc
from src.knowledge import tool as kt

S = {"secret": "TOPSECRET"}


class _Svc:
    def __init__(self, status, result):
        self._status, self._result = status, result

    def status(self):
        return self._status

    def search(self, *a, **k):
        return self._result


def _build(monkeypatch, status, result, verdict, **kw):
    monkeypatch.setattr(documents, "get_knowledge_service",
                        lambda: _Svc(status, result))
    monkeypatch.setattr(kc, "_gate_config", lambda: {"zero_threshold": False})
    monkeypatch.setattr(kc, "_gate_verdict", lambda *a: verdict)
    return kc.build_knowledge_context("q", **kw)


_GATEWAY = {"gate": "gateway", "outcome": "legacy_no_relevant"}


def test_enabled_and_status_flags_judged(monkeypatch):
    out = _build(monkeypatch, {"enabled": True}, {"hits": []}, _GATEWAY,
                 enabled="false", principal="alice")
    assert out["used"] is False and out["reason"] == "disabled_by_user"
    out = _build(monkeypatch, {"enabled": "false", "reason": S},
                 {"hits": []}, _GATEWAY, principal="alice")
    assert out["used"] is False and out["reason"] == "unavailable"
    assert "TOPSECRET" not in repr(out)
    out = _build(monkeypatch, "junk", {"hits": []}, _GATEWAY)
    assert out["used"] is False and out["reason"] == "unavailable"
    out = _build(monkeypatch, {"enabled": True}, "junk", _GATEWAY)
    assert out["used"] is False
    assert "TOPSECRET" not in repr(out)


def test_verdict_tamper_no_crash_no_secret(monkeypatch):
    verdict = {"gate": "knowledge", "outcome": "authoritative_no_relevant",
               "reason": "weird", "verdict_status": "no_relevant",
               "verdict_reason": "weird"}
    result = {"hits": [], "retrieval": {
        "status": "no_relevant", "reason": "weird",
        "thresholds": {"api_key": "TOPSECRET", "min": 0.5}}}
    out = _build(monkeypatch, {"enabled": True}, result, verdict)
    assert out["used"] is False and "TOPSECRET" not in repr(out)
    hit = {"doc_id": "d1", "text": "hello world", "score": 0.9,
           "metadata": {}}
    for indices in ([-1], [5], [True], ["0"], "0"):
        verdict = {"gate": "gateway", "outcome": "inject",
                   "qualified_indices": indices, "top_score": 0.9,
                   "runner_up_score": None, "min_score": 0.1,
                   "min_margin": 0.0}
        out = _build(monkeypatch, {"enabled": True}, {"hits": [hit]},
                     verdict)
        assert out["used"] is False, indices


def test_hit_container_never_injected_or_riding(monkeypatch):
    hit = {"doc_id": S, "text": S, "score": S,
           "metadata": {"document_id": S, "chunk_index": S}}
    verdict = {"gate": "gateway", "outcome": "inject",
               "qualified_indices": [0], "top_score": 0.9,
               "runner_up_score": None, "min_score": 0.1, "min_margin": 0.0}
    out = _build(monkeypatch, {"enabled": True}, {"hits": [hit]}, verdict)
    assert out["used"] is False and "TOPSECRET" not in repr(out)
    src = kc._source_of(hit)
    assert "TOPSECRET" not in repr(src)
    assert src["score"] is None and src["chunk_index"] is None


def test_scope_identity_containers_fail_closed():
    scope = kc._scope_for_principal(S, S)
    assert "TOPSECRET" not in repr(scope)
    assert scope.principal == "" and scope.owns_legacy is False
    assert kc._scope_for_principal("alice", 123).space_id != "123"
    scope = kt._tool_scope(S, S)
    assert "TOPSECRET" not in repr(scope) and scope.principal == ""
    owner, space = kt._resolve_context(S, S)
    assert "TOPSECRET" not in repr((owner, space))
    assert kt._tool_scope("alice", "sp1").space_id == "sp1"


def test_public_metadata_and_facts_judged():
    meta = kc.public_metadata({"used": "false", "reason": S,
                               "context_tokens": S, "hits": "3",
                               "sources": "ab", "diagnostics": "x"})
    assert meta["used"] is False and "TOPSECRET" not in repr(meta)
    assert meta["context_tokens"] == 0 and meta["sources"] == []
    assert meta["diagnostics"] == {}
    assert "TOPSECRET" not in repr(kc._text_fact(S))
    assert kc._decode_value({"kind": "str", "codepoints": [99999999]},
                            None) in (None, "")
    assert kc._decode_value({"kind": "int", "value": "x"}, None) is None
    legit = kc.public_metadata({"used": True, "reason": "", "hits": 2,
                                "context_tokens": 10, "sources": [{}],
                                "diagnostics": {"gate": "knowledge"}})
    assert legit["used"] is True and legit["hits"] == 2


def test_tool_entry_and_outcome_judged(monkeypatch):
    for fn in (lambda: kt.knowledge_ingest_text(S),
               lambda: kt.knowledge_ingest_text("hi", title=S),
               lambda: kt.knowledge_search(S)):
        with pytest.raises(ValueError) as exc:
            fn()
        assert "TOPSECRET" not in str(exc.value)

    class _ToolSvc:
        def ingest(self, *a, **k):
            return {"document_id": S, "chunks": S, "vectors": "3",
                    "deduplicated": "false"}

        def search(self, *a, **k):
            return {"hits": [{"doc_id": S, "text": S, "score": S,
                              "metadata": {"api_key": "TOPSECRET"}}, "junk"],
                    "count": S}

    monkeypatch.setattr(kt, "get_knowledge_service", lambda: _ToolSvc())
    out = kt.knowledge_ingest_text("hello", title="t1")
    assert "TOPSECRET" not in repr(out) and out["deduplicated"] is False
    out = kt.knowledge_search("hello")
    assert "TOPSECRET" not in repr(out)
