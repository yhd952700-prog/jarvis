"""chunk-check guards; see docs/CHUNK-CHECK-20261226.md"""
import pytest
from src.knowledge.vector_store import VectorStore, _chunk_index_of, _owner_visible


def test_index_and_owner_shape():
    assert _chunk_index_of("d#3", {"chunk_index": True}) == 3
    assert _chunk_index_of("d#3", {"chunk_index": -5}) == 3
    assert _chunk_index_of("d#3", {"chunk_index": 7}) == 7
    # bare-string owners is one owner, not substring
    assert _owner_visible({"owner_account_id": "a"}, "alice", True) is False
    assert _owner_visible({"owner_account_id": "alice"}, "alice", True) is True
    # garbage owner never repr-matches
    assert _owner_visible({"owner_account_id": ["alice"]}, {"['alice']"}, False) is False
    assert _owner_visible({}, None, "false") is False


def test_rename_collision_no_loss():
    vs = VectorStore()
    vs.insert("d#0", [1.0, 0.0], {"chunk_index": 0})
    vs.insert("d#1", [0.0, 1.0], {"chunk_index": 0})
    result = vs.rename_document("d", "e")
    assert result["renamed"] is False and result["reason"] == "index_collision"
    assert vs.count() == 2


def test_replace_validates_before_delete():
    vs = VectorStore()
    vs.insert("d#0", [1.0], {"text": "old"})
    with pytest.raises(ValueError):
        vs.replace_prefix("d#", [("d#0", [1.0], {}), (["bad"], [1.0], {})])
    assert vs.count() == 1 and vs.get("d#0")[1]["text"] == "old"
    with pytest.raises(ValueError):  # duplicate ids
        vs.replace_prefix("d#", [("d#0", [1.0], {}), ("d#0", [0.0], {})])
    assert vs.get("d#0")[1]["text"] == "old"


def test_insert_and_search_shape():
    vs = VectorStore()
    for bad in [(["x"], [1.0], {}), ("d#0", "vec", {}),
                ("d#0", [float("nan")], {}), ("d#0", [True], {}),
                ("d#0", [1.0], ["meta"]), ("", [1.0], {})]:
        with pytest.raises(ValueError):
            vs.insert(*bad)
    vs.insert("d#0", [1.0, 0.0], {})
    with pytest.raises(ValueError):
        vs.search([1.0, 0.0], top_k=-1)
    with pytest.raises(ValueError):
        vs.search([1.0, 0.0], top_k="2")
    assert vs.search([1.0, 0.0], top_k=0) == []


def test_get_chunks_garbage_cleaned():
    vs = VectorStore()
    vs._store["d#0"] = ([1.0], {"text": ["a"], "heading_path": "abc",
                                  "page": True, "pages": "xy",
                                  "context_header": ["h"]})
    chunk = vs.get_document_chunks("d")[0]
    assert chunk["text"] == "" and chunk["heading_path"] == []
    assert chunk["page"] is None and chunk["pages"] == []
    assert chunk["page_label"] is None and chunk["context_header"] == ""
