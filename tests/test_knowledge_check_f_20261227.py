"""knowledge-check-f guards: enterprise service residual shapes --
version file_path leak, garbage version/days/category shapes,
clear_expiry false-string, category cycle hang, cross-Space
sibling-name false conflict, tampered rows crashing readers."""
import pytest

from src.ai.knowledge import service as s
from src.ai.knowledge.store import open_knowledge


@pytest.fixture()
def seeded(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_KNOWLEDGE_ENTERPRISE_DB",
                       str(tmp_path / "kb.db"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_FILES_DIR",
                       str(tmp_path / "files"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_TANTIVY_DIR",
                       str(tmp_path / "tantivy"))
    did = "doc_test1"
    with open_knowledge() as c:
        c.execute(
            "INSERT INTO kb_documents (id,owner,space_id,project_id,"
            "category_id,doc_key,title,current_version,source_type,"
            "source_ref,origin_filename,mime,visibility,tags,"
            "description,expires_at,expiry_notice_days,status,"
            "created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,"
            "?,?,?,?,?,?,?,?,?,?,?)",
            (did, "alice", "", "", None, "doc1", "Doc1", 1, "text",
             "", "", "text/plain", "team", "[]", "", None, 30,
             "active", "2026-01-01T00:00:00", "2026-01-01T00:00:00"))
        c.execute(
            "INSERT INTO kb_document_versions (id,document_id,version,"
            "content_hash,extracted_text,chunk_count,file_path,"
            "origin_filename,mime,size_bytes,text_source,note,"
            "created_by,created_at) VALUES (?,?,?,?,?,?,?,?,?,"
            "?,?,?,?,?)",
            ("ver1", did, 1, "h", "hello knowledge world", 1,
             str(tmp_path / "files" / "secret-original.pdf"),
             "orig.pdf", "application/pdf", 123, "manual_text", "",
             "alice", "2026-01-01T00:00:00"))
        c.commit()
    return s.Viewer("alice", ("alice",)), did


def test_version_views_never_leak_file_path(seeded):
    v, did = seeded
    doc = s.get_document(v, did)
    assert all("file_path" not in row for row in doc["versions"])
    assert "file_path" not in s.get_version(v, did, 1)


def test_garbage_version_and_max_chars_neutral(seeded):
    v, did = seeded
    for bad in (True, "1", {"api_key": "SECRET123"}, 0, -1, 1.5):
        with pytest.raises(s.KnowledgeError):
            s.get_version(v, did, bad)
        with pytest.raises(s.KnowledgeError):
            s.diff_versions(v, did, bad, 1)
    out = s.get_version(v, did, 1, max_chars=-1)
    assert out["text"] == "" and out["text_truncated"] is True
    out = s.get_version(v, did, 1, max_chars={"x": 1})
    assert out["text"] == "hello knowledge world"


def test_clear_expiry_false_string_does_not_clear(seeded):
    v, did = seeded
    s.update_document(v, did, expires_at="2099-01-01")
    out = s.update_document(v, did, title="Doc1", clear_expiry="false")
    assert out["expires_at"] is not None
    out = s.update_document(v, did, clear_expiry=True)
    assert out["expires_at"] is None


def test_garbage_entry_shapes_invalid_not_crash(seeded):
    v, did = seeded
    bad = {"api_key": "SECRET123"}
    for fn in (
        lambda: s.update_document(v, did, category_id=bad),
        lambda: s.update_document(v, did, expiry_notice_days=bad),
        lambda: s.update_document(v, did, expiry_notice_days=True),
        lambda: s.expiring_documents(v, days=bad),
        lambda: s.list_documents(v, expiring_within_days="x"),
        lambda: s.ingest_text(v, text=bad, title="x"),
        lambda: s.create_category(v, name="C1", parent_id=bad),
    ):
        with pytest.raises(s.KnowledgeError) as exc:
            fn()
        assert "SECRET123" not in str(exc.value)
    cat = s.create_category(v, name="CatA")
    with pytest.raises(s.KnowledgeError):
        s.update_category(v, cat["id"], parent_id=bad)


def test_update_category_name_space_isolated(seeded):
    v, _did = seeded
    v2 = s.Viewer("bob", ("bob",), space_id="space2")
    s.create_category(v2, name="SharedName")
    cat = s.create_category(v, name="OtherName")
    out = s.update_category(v, cat["id"], name="SharedName")
    assert out["name"] == "SharedName"


def test_category_cycle_does_not_hang(seeded):
    cats = {"a": {"id": "a", "parent_id": "b"},
            "b": {"id": "b", "parent_id": "a"}}
    assert sorted(s._descendant_ids(cats, "a")) == ["a", "b"]


def test_tampered_rows_do_not_crash_readers(seeded):
    v, did = seeded
    with open_knowledge() as c:
        c.execute("UPDATE kb_documents SET current_version='false'"
                  " WHERE id=?", (did,))
        c.execute("UPDATE kb_document_versions SET chunk_count=-5,"
                  "size_bytes='x' WHERE document_id=?", (did,))
        c.commit()
    listed = s.list_documents(v)
    assert listed["documents"][0]["current_version"] == 0
    assert listed["documents"][0]["chunk_count"] == 0
    assert s.get_document(v, did)["current_version"] == 0
    summary = s._doc_summary(
        {"id": "d", "title": 123, "doc_key": 456, "owner": 789,
         "visibility": "bogus", "current_version": "false",
         "category_id": None}, {},
        {"chunk_count": -5, "size_bytes": "x"})
    assert summary["visibility"] == "private"
    assert summary["title"] == "" and summary["doc_key"] == ""
    view = s._category_view(
        {"id": "c", "name": 123, "visibility": "bogus",
         "description": {"api_key": "SECRET123"}, "created_by": 456,
         "space_id": 789, "system": "false"}, [], count="x")
    assert view["document_count"] == 0
    assert "SECRET123" not in str(view)
    assert view["visibility"] == "private" and view["system"] is False
