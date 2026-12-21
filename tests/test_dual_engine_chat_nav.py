"""Chat navigation judgement: TS sole authority (dual122 A).

The open-view judgement of src/gateway/chat_nav.py lives in
sidecar/src/chat-nav.ts; Python only extracts typed facts
(has_text / open_hint booleans, per-page phrase-hit booleans)
and refills page_id/hash/title locally. The user's chat text,
the phrase catalogue and titles never cross IPC. Core
unavailable fails closed.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from src.dual_engine import chat_nav as contract
from src.gateway import chat_nav as chat_nav_module

ROOT = Path(__file__).resolve().parents[1]


def test_contract_methods_and_envelope():
    assert "resolve" in contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_ts_catalogue_order_matches_python_pages():
    ts = (ROOT / "sidecar" / "src" / "chat-nav.ts").read_text(
        encoding="utf-8")
    match = re.search(r"PAGE_ORDER = \[(.*?)\] as const", ts, re.S)
    assert match is not None
    order = re.findall(r'"([^"]+)"', match.group(1))
    assert order == list(chat_nav_module.PAGES)


@pytest.mark.parametrize(
    ("text", "page"),
    [
        ("打开操作台", "ops"),
        ("帮我打开连接中心", "connections"),
        ("打开治理面", "governance"),
        ("open governance", "governance"),
        ("打开企业总览", "Operations"),
        ("打开总览", "Overview"),
        ("show files page", "Files"),
        ("进入备份", "Backup"),
    ],
)
def test_resolve_open_view_through_ts_core(text, page):
    found = chat_nav_module.resolve_open_view(text)
    assert found is not None
    assert found["page_id"] == page
    assert found["hash"] == f"#/p/{page}"
    assert found["title"] == chat_nav_module.PAGES[page]["title"]


def test_resolve_requires_open_intent():
    assert chat_nav_module.resolve_open_view("操作台今天怎么样") is None
    assert chat_nav_module.resolve_open_view("随便聊聊") is None
    assert chat_nav_module.resolve_open_view("") is None
    assert chat_nav_module.resolve_open_view(None) is None
    assert chat_nav_module.resolve_open_view("打开") is None


def test_core_unavailable_fails_closed(monkeypatch):
    def _down(*args, **kwargs):
        raise contract.SidecarUnavailableError("core down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        chat_nav_module.resolve_open_view("打开操作台")
