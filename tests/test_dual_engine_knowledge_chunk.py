"""Knowledge chunk judgement: TS sole authority (dual146 A)."""
from __future__ import annotations

import pytest

from src.dual_engine import knowledge_chunk as contract
from src.knowledge.chunker import (
    chunk_by_sentences,
    chunk_document_structured,
    chunk_paged_document,
    chunk_text,
)


def test_contract_methods_and_envelope():
    assert frozenset({
        "text", "sentences", "structured_blocks",
        "structured_group", "structured_merge", "paged",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_chunk_text_window_and_overlap_normalisation():
    assert chunk_text("abcdefghij", chunk_size=4, chunk_overlap=2) == [
        "abcd", "cdef", "efgh", "ghij", "ij"]
    assert chunk_text("abcdefghij", chunk_size=4, chunk_overlap=4) == [
        "abcd", "cdef", "efgh", "ghij", "ij"]
    assert chunk_text("") == []
    assert chunk_text("hello world") == ["hello world"]


def test_chunk_by_sentences_grouping():
    text = "One two three. Four five six! Seven eight nine?"
    chunks = chunk_by_sentences(text, chunk_size=20, chunk_overlap=5)
    assert chunks
    assert chunks[-1].endswith("nine?")
    assert chunk_by_sentences("   ") == []


def test_structured_headings_table_code_and_merge():
    doc = (
        "# 第一章 总则\n"
        "导语一句。\n"
        "\n"
        "## 第一节 范围\n"
        "正文内容在这里，说明范围与对象，足够长的一段文字用于成块。\n"
        "\n"
        "| 列 | 值 |\n"
        "| --- | --- |\n"
        "| a | 1 |\n"
        "\n"
        "```python\n"
        "print('x')\n"
        "```\n"
    )
    chunks = chunk_document_structured(doc, chunk_size=200)
    paths = [c.heading_path for c in chunks]
    assert ("第一章 总则", "第一节 范围") in paths
    assert any(c.text.startswith("| 列") for c in chunks)
    assert any(c.text.startswith("```python") for c in chunks)
    assert [c.index for c in chunks] == list(range(len(chunks)))
    with pytest.raises(ValueError, match="chunk_size must be positive"):
        chunk_document_structured("正文", chunk_size=0)
    assert chunk_document_structured("  \n ", chunk_size=0) == []


def test_paged_cross_page_stitch():
    pages = [
        (1, "这一句还没有说完"),
        (2, "就跨到了下一页。后续内容。"),
        (3, "第三页独立成段，句子完整。"),
    ]
    chunks = chunk_paged_document(pages, chunk_size=200)
    assert chunks[0].page == 1
    assert chunks[0].pages == (1, 2)
    assert "还没有说完" in chunks[0].text
    assert "跨到了下一页" in chunks[0].text
    assert chunks[-1].page == 3
