"""Docling (docling-slim) single-exit guard, Hughes 2026-12-30 batch 3."""
import json

from src.common.docling_doc import docling_markdown


def test_docling_markdown_from_document_json():
    payload = json.dumps({
        "schema_name": "DoclingDocument", "version": "1.13.0",
        "name": "t", "origin": None,
        "furniture": {"self_ref": "#/furniture", "parent": None,
                      "children": [], "content_layer": "furniture",
                      "name": "_root_", "label": "unspecified"},
        "body": {"self_ref": "#/body", "parent": None, "children": [{"cref": "#/texts/0"}],
                 "content_layer": "body", "name": "_root_",
                 "label": "unspecified"},
        "groups": [], "texts": [{"self_ref": "#/texts/0", "parent": {"cref": "#/body"}, "children": [], "content_layer": "body", "label": "text", "prov": [], "orig": "hello jarvis", "text": "hello jarvis"}], "pictures": [], "tables": [],
        "key_value_items": [], "form_items": [], "pages": {},
    })
    out = docling_markdown(payload)
    assert out is not None
    assert out["provider"] == "docling-slim"
    assert out["markdown"] == "hello jarvis"


def test_docling_markdown_rejects_garbage():
    assert docling_markdown("not json") is None
    assert docling_markdown('{"a": 1}') is None
