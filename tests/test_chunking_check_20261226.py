"""chunking-check guards; see docs/CHUNKING-CHECK-20261226.md"""
import pytest

from src.ai.knowledge.text import excerpt, split_chunks
from src.common.chunking import ChunkingError, chunked_batches
from src.knowledge.chunker import (
    TextChunk,
    chunk_by_sentences,
    chunk_document_structured,
    chunk_paged_document,
    chunk_text,
)


def test_text_shape_refused_not_repr():
    for fn in (chunk_text, chunk_by_sentences, chunk_document_structured,
               split_chunks):
        for bad in (["a" * 600], b"a" * 600, 12345, {"x": 1}):
            with pytest.raises(TypeError):
                fn(bad)
        assert fn(None) == []
    assert chunk_text("hello world", chunk_size=5, chunk_overlap=0)
    assert all(isinstance(c, str) for c in chunk_text("a" * 600))


def test_paged_shape():
    for bad in ("ab", [(1, "x", "extra")], [("x", "body text here")],
                [(True, "body text here")], [(-3, "body text here")],
                [(0, "body text here")], [(1, ["body"])], [1], None):
        with pytest.raises((TypeError, ValueError)):
            chunk_paged_document(bad)
    chunks = chunk_paged_document([(2, "hello world body text here")])
    assert chunks and chunks[0].page == 2 and chunks[0].pages == (2,)


def test_textchunk_direct_shape():
    for kwargs in ({"text": ["x"]}, {"text": 123},
                   {"text": "x", "heading_path": "abc"},
                   {"text": "x", "heading_path": (1,)},
                   {"text": "x", "index": True},
                   {"text": "x", "index": -1},
                   {"text": "x", "page": "2"},
                   {"text": "x", "pages": "12"},
                   {"text": "x", "pages": (0,)}):
        with pytest.raises((TypeError, ValueError)):
            TextChunk(**kwargs)
    chunk = TextChunk("body", ["H1", "H2"], 0, page=2, pages=[2, 3])
    assert chunk.heading_path == ("H1", "H2") and chunk.pages == (2, 3)
    assert chunk.context_header == "H1 / H2"


def test_excerpt_shape():
    for bad_limit in ("x", -5, 0, True, 1.5):
        with pytest.raises((TypeError, ValueError)):
            excerpt("hello world " * 30, "hello", limit=bad_limit)
    with pytest.raises(TypeError):
        excerpt(["hello"], "hello")
    assert excerpt(None, "hello") == ""
    assert excerpt("hello world", None) == "hello world"


def test_batches_huge_size_clean_refusal():
    with pytest.raises(ChunkingError):
        list(chunked_batches([1, 2, 3], 10 ** 30))
    assert list(chunked_batches([1, 2, 3], 2)) == [[1, 2], [3]]
