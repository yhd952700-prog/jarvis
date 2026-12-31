"""Document limits judgement: TS sole authority (dual119 A).

The limit/structure judgement of src/documents/generate.py
lives in sidecar/src/document-limits.ts; Python only extracts
typed facts (lengths/counts/kinds/opaque sheet-name codes)
and refills text locally. Core unavailable fails closed.
"""
from __future__ import annotations

import pytest

from src.documents.generate import generate_pdf, generate_pptx, generate_xlsx
from src.dual_engine import document_limits as contract


def test_contract_methods_and_envelope():
    assert "pdf" in contract.METHODS
    assert "xlsx_sheets" in contract.METHODS
    assert "pptx_slides" in contract.METHODS
    req = contract.build_request("pdf", "global_legacy",
                                 {"title_len": 3})
    assert req["space_id"] == "global_legacy"
    with pytest.raises(contract.DocumentLimitsContractError):
        contract.build_request("nope", "global_legacy", {})


def test_generate_validation_messages_preserved():
    with pytest.raises(ValueError, match="文档标题不能为空"):
        generate_pdf("  ")
    with pytest.raises(ValueError, match="单段太长"):
        generate_pdf("t", ["x" * 5001])
    with pytest.raises(ValueError, match="工作表名不合法"):
        generate_xlsx([{"name": "a/b", "rows": []}])
    with pytest.raises(ValueError, match="工作表名重复"):
        generate_xlsx([{"name": "x", "rows": []},
                       {"name": " x ", "rows": []}])
    with pytest.raises(ValueError, match="单页要点太多"):
        generate_pptx("t", [{"title": "s", "bullets": ["b"] * 51}])
    # Default sheet name plan comes from the TS core.
    data = generate_xlsx([{"name": "  ", "rows": [["a", 1, None, True]]}])
    assert data[:2] == b"PK"


def test_core_unavailable_fails_closed(monkeypatch):
    def boom(*args, **kwargs):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client",
                        lambda: type("C", (), {"call": staticmethod(boom)})())
    with pytest.raises(contract.SidecarUnavailableError):
        generate_pdf("标题", ["正文"])
