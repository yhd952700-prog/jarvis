"""document-check 续批 c guards: verdict backfill/gateway errors."""
from __future__ import annotations

import asyncio

import pytest
from fastapi import HTTPException

from src.common.document_value import document_verdict_or_none
from src.documents import generate as gen
from src.gateway.documents import _generate, _space_or_400


def _fake_judge(plans):
    def judge(method, space, params):
        if method == "xlsx_count":
            return {"ok": True}
        return {"ok": True, "name_plans": plans}
    return judge


def test_tampered_xlsx_verdict_rejected(monkeypatch):
    monkeypatch.setattr(gen._limits, "judge", _fake_judge(
        [{"use_default": False, "final_code": 99999}]))
    with pytest.raises(ValueError):
        gen.generate_xlsx([{"name": "", "rows": [[1]]}])
    monkeypatch.setattr(gen._limits, "judge", _fake_judge(
        [{"use_default": False, "final_code": 0}] * 2))
    with pytest.raises(ValueError):
        gen.generate_xlsx([{"name": "A", "rows": [[1]]},
                           {"name": "A", "rows": [[2]]}])


def test_tampered_ok_verdict_over_limits_rejected():
    facts = {"title_error": False, "title_len": 201,
             "para_error": False, "para_count": 0,
             "para_max_len": 0, "table_error": False,
             "table_rows": []}
    assert document_verdict_or_none("pdf", {"ok": True},
                                    facts=facts) is None
    facts["title_len"] = 5
    facts["para_error"] = True
    assert document_verdict_or_none("pdf", {"ok": True},
                                    facts=facts) is None
    facts["para_error"] = False
    assert document_verdict_or_none("pdf", {"ok": True},
                                    facts=facts) == {"ok": True}
    assert document_verdict_or_none(
        "xlsx_count", {"ok": True}, facts={"count": 21}) is None
    assert document_verdict_or_none(
        "xlsx_count", {"ok": True}, facts={"count": 1}) == {"ok": True}


def test_bogus_extraction_refusal_neutral(monkeypatch):
    def judge(method, space, params):
        raise gen._limits.DocumentLimitsRefusalError(
            "extraction_error", "x",
            {"stage": "nope", "sheet": 7, "row": 3})
    monkeypatch.setattr(gen._limits, "judge", judge)
    with pytest.raises(ValueError) as ei:
        gen.generate_pdf("t", ["p"])
    assert "nope" not in str(ei.value)


def test_gateway_space_and_type_errors_are_400():
    with pytest.raises(HTTPException) as ei:
        _space_or_400(None, "a b")
    assert ei.value.status_code == 400

    def boom():
        raise TypeError("secret-internal-detail")
    with pytest.raises(HTTPException) as ei:
        asyncio.run(_generate(boom))
    assert ei.value.status_code == 400
    assert "secret" not in str(ei.value.detail)
