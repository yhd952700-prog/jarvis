"""HTML-text judgement sole authority is the TS core
(dual255 A): src/common/html_text.py judges through
sidecar/src/html-text-judgement.ts via the resident test
transport injected in conftest; only typed facts cross IPC
and a core outage fails closed.
"""
from __future__ import annotations

import pytest

import src.dual_engine.html_text_judgement as contract
from src.common.html_text import HtmlTextError, extract_html_text

DOC = (
    "<html><head><title>运维手册</title>"
    "<script>var leak = 'SECRET';</script></head>"
    "<body><h1>概览</h1><p>欢迎 &amp; 使用。</p>"
    "<h2>步骤</h2><ul><li>第一步</li><li>第二步</li></ul>"
    "</body></html>"
)


def test_title_and_block_assembly():
    result = extract_html_text(DOC)
    assert result.title == "运维手册"
    assert result.text == (
        "# 概览\n\n欢迎 & 使用。\n\n## 步骤\n\n- 第一步\n\n- 第二步"
    )
    assert "SECRET" not in result.text


def test_structure_quirks_preserved():
    assert extract_html_text(
        "<h1>Alpha<h2>Beta</h2><p>body</p>"
    ).text == "# Alpha\n\n## Beta\n\nbody"
    assert extract_html_text(
        "<svg><title>icon</title><text>label</text></svg><p>body</p>"
    ).title is None
    assert extract_html_text(
        "<table><tr><td>a<td>b<tr><td>c<td>d</table>"
    ).text == "| a | b |\n\n| c | d |"
    assert extract_html_text(
        "<ul><li><p>para</p>tail</li><li>two</li></ul>"
    ).text == "- para tail\n\n- two"
    assert extract_html_text("<p>a<b>c</b>d</p>").text == "acd"
    assert extract_html_text("   ").text == ""


def test_gates_fail_closed():
    with pytest.raises(HtmlTextError):
        extract_html_text(123)  # type: ignore[arg-type]
    with pytest.raises(HtmlTextError):
        extract_html_text("<div>" * 2000 + "deep" + "</div>" * 2000)


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        extract_html_text("   ")
