"""Link-header judgement sole authority is the TS core
(dual254 A): src/common/link_header.py judges through
sidecar/src/link-header-judgement.ts via the resident test
transport injected in conftest; only typed facts cross IPC
and a core outage fails closed.
"""
from __future__ import annotations

import pytest

import src.dual_engine.link_header_judgement as contract
from src.common.link_header import (
    LinkHeaderError,
    link_query_param,
    link_url_for_rel,
    parse_link_header,
)

HEADER = (
    '<https://example.com/items?page_info=abc,def&x=1>; '
    'rel="next previous", '
    '<https://example.com/items?page_info=zzz>; rel=prev'
)


def test_parse_and_rel_selection():
    entries = parse_link_header(HEADER)
    assert [entry["url"] for entry in entries] == [
        "https://example.com/items?page_info=abc,def&x=1",
        "https://example.com/items?page_info=zzz",
    ]
    assert link_url_for_rel(HEADER, " NEXT ") == entries[0]["url"]
    assert link_url_for_rel(HEADER, "missing") is None
    assert link_query_param(HEADER, "next", "page_info") == "abc,def"
    assert link_query_param(HEADER, "next", "missing") is None
    assert link_query_param(HEADER, "missing", "page_info") is None


def test_gates_fail_closed():
    assert parse_link_header("   ") == []
    with pytest.raises(LinkHeaderError):
        parse_link_header(123)  # type: ignore[arg-type]
    with pytest.raises(LinkHeaderError):
        parse_link_header("x" * 8193)
    with pytest.raises(LinkHeaderError):
        parse_link_header("<https://example.com/>; rel=next\r\nX: y")
    with pytest.raises(LinkHeaderError):
        parse_link_header("garbage")
    with pytest.raises(LinkHeaderError):
        parse_link_header("<ftp://example.com/>; rel=next")


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        parse_link_header("   ")
