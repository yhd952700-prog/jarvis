"""Web-extract judgement sole authority is the TS core
(dual253 A): src/common/web_extract.py judges through
sidecar/src/web-extract-judgement.ts via the resident test
transport injected in conftest; only typed facts cross IPC
and a core outage fails closed.
"""
from __future__ import annotations

import sys
import types

import pytest

import src.dual_engine.web_extract_judgement as contract
from src.common import web_extract
from src.common.web_extract import (
    WebExtractError,
    extract_web_article,
    web_extract_status,
)


def _fake_sanitize(monkeypatch):
    mod = types.ModuleType("src.common.html_sanitize")

    class HtmlSanitizeError(ValueError):
        pass

    mod.HtmlSanitizeError = HtmlSanitizeError
    mod.clean_html_document = lambda html: html
    monkeypatch.setitem(sys.modules, "src.common.html_sanitize", mod)
    return mod


def _fake_trafilatura(monkeypatch, *, markdown=None, document=None):
    mod = types.ModuleType("trafilatura")
    mod.__version__ = "9.9"
    mod.bare_extraction = lambda html, with_metadata=True: document
    mod.extract = lambda html, output_format="markdown": markdown
    monkeypatch.setitem(sys.modules, "trafilatura", mod)
    return mod


def test_empty_and_type_gate():
    out = extract_web_article("   ")
    assert out.method == "lxml-fulltext"
    assert out.fallback_reason == "empty_input"
    assert out.text == ""
    with pytest.raises(WebExtractError):
        extract_web_article(123)  # type: ignore[arg-type]


def test_article_success_cleans_metadata(monkeypatch):
    _fake_sanitize(monkeypatch)
    doc = types.SimpleNamespace(
        title="  Title ", author="", date=" 2026-12-23 ")
    _fake_trafilatura(
        monkeypatch, markdown="x" * 250, document=doc)
    out = extract_web_article(
        "<html><head><title>T</title></head>"
        "<body><p>hello</p></body></html>")
    assert out.method == "trafilatura"
    assert out.fallback_reason is None
    assert out.title == "Title"
    assert out.author is None
    assert out.date == "2026-12-23"
    assert out.text == "x" * 250


def test_too_short_falls_back(monkeypatch):
    _fake_sanitize(monkeypatch)
    _fake_trafilatura(
        monkeypatch, markdown="short",
        document=types.SimpleNamespace(
            title="t", author=None, date=None))
    out = extract_web_article(
        "<html><body><p>hello world</p></body></html>")
    assert out.method == "lxml-fulltext"
    assert out.fallback_reason == "article_too_short"
    assert "hello world" in out.text


def test_status_skeleton(monkeypatch):
    _fake_trafilatura(monkeypatch)
    assert web_extract_status() == {
        "engine": "trafilatura",
        "enabled": True,
        "version": "9.9",
        "fallback": "lxml-fulltext",
    }


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        extract_web_article("   ")
    assert web_extract.MAX_INPUT_CHARS == 2_000_000
