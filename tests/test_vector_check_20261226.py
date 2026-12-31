"""Vector-check 20261226 guards."""
import sqlite3
import pytest
from src.common.vector_value import texts_or_raise, validated_vectors
from src.knowledge.vector_store import VectorStore, PersistentVectorStore, tokenize_for_index, query_tokens
from src.knowledge.embedding import MockEmbedder, LocalHashingEmbedder, OllamaEmbedder, OpenAICompatibleEmbedder
import src.knowledge.embedding as E

def test_texts_and_vectors_shape():
    with pytest.raises(ValueError): texts_or_raise("abc")
    with pytest.raises(ValueError): texts_or_raise(["a", 1])
    assert texts_or_raise(["a"]) == ["a"]
    with pytest.raises(ValueError): validated_vectors([["a"]], 1)
    with pytest.raises(ValueError): validated_vectors([[1.0],[1.0,2.0]], 2)
    with pytest.raises(ValueError): validated_vectors([[]], 1)
    assert validated_vectors([[1,2]],1)==[[1.0,2.0]]

def test_provider_garbage_fail_closed(monkeypatch):
    monkeypatch.setattr(E,"_post_json",lambda *a,**k: ["x"])
    with pytest.raises(E.EmbeddingUnavailableError): OllamaEmbedder(model="m").embed(["x"])
    monkeypatch.setattr(E,"_post_json",lambda *a,**k: {"embeddings":[["a",float("nan")]]})
    with pytest.raises(E.EmbeddingUnavailableError): OllamaEmbedder(model="m").embed(["x"])
    monkeypatch.setattr(E,"_post_json",lambda *a,**k: {"data":[{"embedding":[1.0]},{"embedding":[1.0,2.0]}]})
    with pytest.raises(E.EmbeddingUnavailableError):
        OpenAICompatibleEmbedder(model="m",base_url="http://x",api_key="k").embed(["a","b"])
    with pytest.raises(ValueError): MockEmbedder(dimension=0)
    with pytest.raises(ValueError): LocalHashingEmbedder(dimensions=0)
    with pytest.raises(ValueError): MockEmbedder(dimension=2).embed("abc")
    with pytest.raises(ValueError): LocalHashingEmbedder(dimensions=8).embed("hello")

def test_timeout_bounded(monkeypatch):
    for v in ["nan","inf","-5","1e30","abc"]:
        monkeypatch.setenv("JARVIS_EMBEDDING_TIMEOUT",v)
        assert 0.2 <= E._timeout() <= 600

def test_store_search_and_id_shape(tmp_path):
    s=VectorStore(); s.insert("doc#0",[1.0,0.0],{"text":"hello","source":["x"],"title":{"a":1},"page_count":"3"})
    with pytest.raises(ValueError): s.search([1,0],threshold="0.5")
    with pytest.raises(ValueError): s.search([1,0],threshold=float("nan"))
    assert s.delete(["doc#0"]) is False
    assert s.get(["doc#0"]) is None
    with pytest.raises(ValueError): s.upsert_document("d#",[("d#0",[1.0],{})],["h"],"d")
    assert tokenize_for_index(["hello"])==""
    assert query_tokens("a b c",limit=0)==[]
    with pytest.raises(ValueError): query_tokens("a b",limit="2")
    docs,_=s.list_documents(); assert docs[0]["source"] is None and docs[0]["page_count"] is None
    assert s.raw_documents()[0]["filename"] is None
    # returned metadata is a copy
    s.search([1,0])[0][2]["text"]="poison"
    assert s.get("doc#0")[1]["text"]=="hello"

def test_persistent_shape_and_legacy(tmp_path):
    p=str(tmp_path/"v.db"); s=PersistentVectorStore(p)
    s.insert("doc#0",[1.0,0.0],{"text":"hello"})
    with pytest.raises(ValueError): s.hybrid_search("hello",[1,0],top_k=-1)
    with pytest.raises(ValueError): s.hybrid_search("hello",[1,0],top_k="4")
    assert s.rename_document("doc",["x"])["renamed"] is False
    with pytest.raises(ValueError): s.set_index_meta(a=None)
    with pytest.raises(ValueError): s.set_index_meta(b=["x"])
    s.set_index_meta(embedding_dim=2); assert s.get_index_meta()["embedding_dim"]=="2"
    with pytest.raises(ValueError): s.replace_prefix(["doc#"],[("doc#0",[1.0],{})])
    with pytest.raises(ValueError): s.upsert_document("doc#",[("doc#0",[1.0],{})],["h"],"doc")
    s.close()
    c=sqlite3.connect(p)
    c.execute("INSERT INTO knowledge_vectors VALUES ('bad#0','[\"a\",NaN,true]','{}','2026')")
    c.execute("INSERT INTO knowledge_vectors VALUES ('','[1.0]','{}','2026')")
    c.commit(); c.close()
    s2=PersistentVectorStore(p)
    assert "bad#0" not in s2._store and "" not in s2._store
    assert s2.dimension_distribution()=={2:1}
    s2.close()
