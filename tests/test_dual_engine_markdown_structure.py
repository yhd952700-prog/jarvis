"""Markdown structure judgement: TS sole authority (dual148 A)."""
from __future__ import annotations

import pytest

from src.common.markdown_structure import (
    categorized_bullet_items,
    first_heading,
    first_paragraph,
)
from src.dual_engine import markdown_structure as contract


def test_contract_methods_and_envelope():
    assert frozenset({
        "first_heading", "first_paragraph", "categorized_bullet_items",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_first_heading_and_paragraph():
    body = "# **Hello** [World](https://example.com)\n\nFirst *para* here.\n"
    assert first_heading(body) == "Hello World"
    assert first_paragraph(body) == "First para here."
    assert first_heading("```\n# not heading\n```\n") == ""
    assert first_heading("#hashtag\n") == ""
    assert first_heading("") == ""
    assert first_heading(None) == ""  # type: ignore[arg-type]
    assert first_paragraph("![alt only](x.png)\n\nReal text.\n") == "Real text."
    assert first_paragraph("> quoted\n\n- item\n") == ""


def test_categorized_bullet_items():
    text = (
        "# Cat A\n\n- one\n- two\n  - nested\n\n"
        "1. ordered\n\n> - quoted\n\n# Cat B\n\n- three\n"
    )
    assert categorized_bullet_items(text) == [
        ("Cat A", "one"), ("Cat A", "two"),
        ("Cat A", "nested"), ("Cat B", "three"),
    ]
    assert categorized_bullet_items("- loose\n") == [("", "loose")]
    assert categorized_bullet_items("") == []
    assert categorized_bullet_items(None) == []  # type: ignore[arg-type]


def test_core_unavailable_fails_closed(monkeypatch):
    def boom(*args, **kwargs):
        raise contract.MarkdownStructureContractError("down")

    monkeypatch.setattr(contract, "judge", boom)
    with pytest.raises(contract.MarkdownStructureContractError):
        first_heading("# Hi\n")
