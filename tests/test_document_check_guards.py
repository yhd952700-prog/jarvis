"""document-check 20261226 guards: document generate/admin shapes."""
from __future__ import annotations

import io

import pytest

from src.documents.generate import generate_pdf, generate_pptx, generate_xlsx
from src.gateway.documents import _filename, _validated_space_id
from src.knowledge.documents import KnowledgeDocumentService


def test_generate_container_text_never_repr_rides():
    with pytest.raises((TypeError, ValueError)):
        generate_pdf(["x"])
    with pytest.raises((TypeError, ValueError)):
        generate_pdf({"token": "secret"})
    with pytest.raises((TypeError, ValueError)):
        generate_pdf("T", [["a"]])
    with pytest.raises((TypeError, ValueError)):
        generate_pptx(["T"])
    with pytest.raises((TypeError, ValueError)):
        generate_pptx("T", [{"title": "s", "bullets": [{"token": "x"}]}])
    with pytest.raises((TypeError, ValueError)):
        generate_xlsx([{"name": ["s"], "rows": []}])
    with pytest.raises((TypeError, ValueError)):
        generate_xlsx([{"name": "s", "rows": [[{"token": "x"}]]}])


def test_generate_bare_string_never_char_split():
    with pytest.raises((TypeError, ValueError)):
        generate_pdf("T", "hello")
    with pytest.raises((TypeError, ValueError)):
        generate_pdf("T", [], "ab")
    with pytest.raises((TypeError, ValueError)):
        generate_pdf("T", [], ["ab"])
    with pytest.raises((TypeError, ValueError)):
        generate_xlsx([{"name": "s", "rows": "ab"}])
    with pytest.raises((TypeError, ValueError)):
        generate_xlsx([{"name": "s", "rows": ["ab"]}])
    with pytest.raises((TypeError, ValueError)):
        generate_pptx("T", [{"title": "s", "bullets": "hello"}])


def test_generate_nonfinite_and_illegal_chars_rejected_not_fake():
    with pytest.raises((TypeError, ValueError)):
        generate_xlsx([{"name": "s", "rows": [[float("nan")]]}])
    with pytest.raises((TypeError, ValueError)):
        generate_xlsx([{"name": "s", "rows": [[float("inf")]]}])
    # Illegal XML chars: ValueError (gateway 400), not openpyxl crash (500).
    with pytest.raises(ValueError):
        generate_xlsx([{"name": "s", "rows": [["a\x00b"]]}])
    with pytest.raises((TypeError, ValueError)):
        generate_pdf("T\x00evil")
    # Normal numeric/None cells still work.
    data = generate_xlsx([{"name": "s", "rows": [[1, 2.5, None, True, "=A1+B1"]]}])
    from openpyxl import load_workbook

    ws = load_workbook(io.BytesIO(data))["s"]
    assert ws["A1"].value == 1 and ws["E1"].value == "=A1+B1"


def test_gateway_filename_and_space_shapes():
    with pytest.raises(ValueError):
        _filename("T", ["pdf"])
    assert _filename(["x"], "pdf") == "document.pdf"
    with pytest.raises(ValueError):
        _validated_space_id(None, ["s"])
    assert _validated_space_id(None, "") == ""
    assert _validated_space_id(None, None) == ""


class _Store:
    def list_documents(self, limit, offset, **kw):
        return (
            [
                {"document_id": ["x"], "source": {"token": "s"},
                 "title": ["t"], "owner": ["o"], "chunks": "banana",
                 "metadata": {"token": "s", "keep": 1}},
                "junk",
                {"document_id": "d1", "source": "a.pdf", "title": "T",
                 "chunks": 2},
            ],
            "banana",
        )

    def raw_documents(self, owners, include_unowned):
        return [
            {"document_id": ["x"], "owner": None,
             "filename": {"token": "s"}, "chunks": "banana"},
            "junk",
            {"owner": ""},
            {"document_id": "d2", "owner": "", "filename": "f.pdf",
             "chunks": 3},
        ]

    def get_document_chunks(self, doc_id):
        assert isinstance(doc_id, str)
        return [
            {"text": "hi", "context_header": "h", "heading_path": "abc",
             "owner_account_id": "o", "space_id": "", "token": "secret",
             "metadata": {"token": "s"}},
            "junk",
            {"text": ["x"], "heading_path": [["y"]],
             "owner_account_id": ["o"]},
        ]

    def delete_document(self, doc_id):
        assert isinstance(doc_id, str)
        return {"deleted": "false", "chunks_removed": "banana"}


def _svc():
    return KnowledgeDocumentService(vector_store=_Store(), embedder=object())


def test_admin_list_cleans_garbage_rows_and_total():
    out = _svc().list_documents(limit="banana", offset=float("nan"))
    assert out["total"] == 1
    assert [d["document_id"] for d in out["documents"]] == ["d1"]
    assert "token" not in str(out)


def test_admin_unassigned_garbage_never_crashes_or_repr():
    out = _svc().unassigned_documents(limit=10, preview_chars="banana")
    assert [d["document_id"] for d in out["documents"]] == ["d2"]
    assert "token" not in str(out)


def test_admin_chunks_owner_delete_shapes():
    svc = _svc()
    assert svc.document_chunks(["x"])["count"] == 0
    assert svc.document_owner(["x"]) is None
    out = svc.document_chunks("d1")
    assert out["count"] == 2
    assert out["chunks"][0]["heading_path"] == ["abc"]
    assert "secret" not in str(out)
    gone = svc.delete_document(["x"])
    assert gone["deleted"] is False and gone["chunks_removed"] == 0
    out = svc.delete_document("d1")
    assert out["deleted"] is False  # "false" never reads deleted
    assert out["chunks_removed"] == 0
