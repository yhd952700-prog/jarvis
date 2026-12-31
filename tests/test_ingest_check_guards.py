"""ingest-check guards 20261226: ingest execution shapes fail-closed."""

import pytest

import src.knowledge.ingest_jobs as ij
from src.knowledge.documents import KnowledgeDocumentService
from src.knowledge.ingest_jobs import IngestJobManager, _Job, _cleanup_source


def test_snapshot_raw_fields_cleaned():
    j = _Job(job_id="x", document_id="d", created_at=["t"],
             started_at={"token": "s"}, error=["boom"],
             error_code={"token": "s"}, note=["n"])
    snap = j.snapshot()
    assert snap["created_at"] == ""
    assert snap["started_at"] is None
    assert snap["error"] is None
    assert snap["error_code"] is None
    assert snap["note"] is None


def test_cleanup_and_payload_shapes():
    _cleanup_source(["/tmp/x"])  # container: no crash, no delete
    _cleanup_source({"p": 1})
    m = IngestJobManager(max_queued=5)
    with pytest.raises(ValueError):
        m.submit(["hello"])
    with pytest.raises(ValueError):
        m.submit_file(["/tmp/x"], "f.txt")
    m.shutdown()


def test_outcome_and_progress_garbage_not_fake():
    class Svc:
        def ingest(self, *a, **k):
            k["on_progress"](["x"], {"y": 1})
            return {"chunks": "banana", "token": "s"}
    m = IngestJobManager(service_factory=lambda: Svc(), max_queued=5)
    snap = m.submit("hello world " * 20)
    out = m.wait(snap["job_id"], timeout=5)
    assert out["status"] == "succeeded"
    assert out["result"] == {"chunks": 0}
    assert out["total_chunks"] == 0
    m.shutdown()

    class Svc2:
        def ingest(self, *a, **k):
            return ["x"]
    m = IngestJobManager(service_factory=lambda: Svc2(), max_queued=5)
    snap = m.submit("hello world " * 20)
    out = m.wait(snap["job_id"], timeout=5)
    assert out["status"] == "succeeded"
    assert out["result"] == {"chunks": 0}
    m.shutdown()


def test_extracted_garbage_terminal_not_running(monkeypatch):
    class Q:
        def summary(self):
            raise RuntimeError("q boom")
    class Ex:
        file_type = ["txt"]
        quality = Q()
        page_count = "banana"
        metadata = [("token", "s")]
        title = ["t"]
        text = "hello world " * 20
        pages = "junk"
        def summary(self):
            return {"token": "s", "pages": 1}
    monkeypatch.setattr(ij, "extract_document", lambda *a, **k: Ex())
    seen = {}
    class Svc:
        def ingest(self, text, **k):
            seen.update(k)
            return {"chunks": 2}
    m = IngestJobManager(service_factory=lambda: Svc(), max_queued=5)
    snap = m.submit_file(b"hi", "f.txt")
    out = m.wait(snap["job_id"], timeout=5)
    assert out["status"] == "succeeded"
    assert out["total_pages"] == 0
    assert out["result"]["extraction"] == {"pages": 1}
    assert "token" not in seen["metadata"]
    assert seen["pages"] is None
    m.shutdown()


def test_documents_ingest_shapes_no_repr_no_token():
    class Emb:
        name = "fake"
        def embed(self, texts):
            return [[0.1, 0.2] for _ in texts]
    class Store:
        items = None
        def get_index_meta(self):
            return None
        def dimension_distribution(self):
            return {}
        def set_index_meta(self, **k):
            pass
        def upsert_document(self, prefix, items, hash_, doc):
            Store.items = items
            return {"removed": "banana", "deduplicated": "false"}
        def count(self):
            return "banana"
    svc = KnowledgeDocumentService(vector_store=Store(), embedder=Emb())
    result = svc.ingest(
        "hello world " * 30, doc_id=["d1"],
        metadata=[("token", "secret")],
        owner_account_id=["alice"], space_id={"s": 1},
        pages="junk", on_progress="junk", cancel_event="junk")
    assert result["deduplicated"] is False
    assert result["previous_chunks"] == 0
    assert result["vectors"] == 0
    meta = Store.items[0][2]
    assert meta["owner_account_id"] == ""
    assert meta["space_id"] == ""
    assert "token" not in meta
    with pytest.raises((TypeError, ValueError)):
        svc.ingest(["hello"])


def test_documents_ingest_bad_vectors_no_write():
    class Emb:
        name = "fake"
        def embed(self, texts):
            return "junk"
    class Store:
        wrote = False
        def get_index_meta(self):
            return None
        def dimension_distribution(self):
            return {}
        def upsert_document(self, *a):
            Store.wrote = True
            return {}
        def count(self):
            return 0
    svc = KnowledgeDocumentService(vector_store=Store(), embedder=Emb())
    with pytest.raises(Exception):
        svc.ingest("hello world " * 30)
    assert Store.wrote is False
