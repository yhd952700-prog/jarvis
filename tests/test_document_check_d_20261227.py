"""document-check 续批 d guards: sheet-name facts/judge space/
refusal secret/status shapes/gateway inner bounds."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.documents import generate as gen
from src.dual_engine import document_limits as dl
from src.gateway.documents import PptxRequest, XlsxRequest
from src.knowledge.documents import KnowledgeDocumentService

SECRET = "sk-live-SECRETVALUE123456"


def _capture_judge(seen):
    def judge(method, space, params):
        seen.append((method, params))
        if method == "xlsx_sheets":
            return {"ok": True, "name_plans": [
                {"use_default": s["name_len"] == 0,
                 "final_code": s["code_default"]
                 if s["name_len"] == 0 else s["code_stripped"]}
                for s in params["sheets"]]}
        return {"ok": True}
    return judge


def test_sheet_name_facts_casefold_and_reserved(monkeypatch):
    seen = []
    monkeypatch.setattr(gen._limits, "judge", _capture_judge(seen))
    with pytest.raises(ValueError):
        gen.generate_xlsx([{"name": "Data", "rows": [[1]]},
                           {"name": "data", "rows": [[2]]}])
    sheets = seen[-1][1]["sheets"]
    # Excel sheet names are case-insensitive: facts must give the
    # TS core the same code so its duplicate gate fires.
    assert sheets[0]["code_stripped"] == sheets[1]["code_stripped"]
    seen.clear()
    with pytest.raises(ValueError):
        gen.generate_xlsx([{"name": "sheet2", "rows": [[1]]},
                           {"name": "", "rows": [[2]]}])
    sheets = seen[-1][1]["sheets"]
    assert sheets[0]["code_stripped"] == sheets[1]["code_default"]
    for bad in ("History", "history", "'x'", "'"):
        seen.clear()
        with pytest.raises(ValueError):
            gen.generate_xlsx([{"name": bad, "rows": [[1]]}])
        assert seen[-1][1]["sheets"][0]["name_bad_char"] is True, bad
    seen.clear()
    gen.generate_xlsx([{"name": "正常表", "rows": [[1]]}])
    assert seen[-1][1]["sheets"][0]["name_bad_char"] is False


def test_judge_garbage_space_fail_closed(monkeypatch):
    calls = []

    class Client:
        def call(self, method, space, params):
            calls.append(space)
            return {"ok": True}

    monkeypatch.setattr(dl, "default_client", lambda: Client())
    for garbage in ({"api_key": SECRET}, 12345, "a b", "x" * 100000):
        with pytest.raises(dl.DocumentLimitsContractError):
            dl.judge("pdf", garbage, {"title_len": 1})
    assert calls == []
    # Explicitly unbound stays on the legacy global bucket.
    assert dl.judge("pdf", "", {"title_len": 1}) == {"ok": True}
    assert dl.judge("pdf", None, {"title_len": 1}) == {"ok": True}
    assert calls == ["global_legacy", "global_legacy"]


def test_refusal_secret_and_unknown_reason_neutral():
    err = dl.DocumentLimitsRefusalError(
        SECRET, f"boom {SECRET} (sheet 0)", {})
    assert SECRET not in err.reason
    assert SECRET not in str(err)
    with pytest.raises(dl.DocumentLimitsContractError) as ei:
        dl.unwrap_response({"ok": False, "error": {
            "name": "DocumentLimitsCoreError", "reason": SECRET,
            "message": f"boom {SECRET}", "params": {}}})
    assert SECRET not in str(ei.value)
    # Known reasons keep working.
    ok = dl.DocumentLimitsRefusalError("title_empty", "empty", {})
    assert ok.reason == "title_empty"


def test_status_garbage_shapes_never_raise_or_ride():
    class Embedder:
        name = {"api_key": SECRET}
        model = {"api_key": SECRET}
        local_fallback = "false"
        local_model = "false"

    class Store:
        backend = {"api_key": SECRET}

        def count(self):
            return {"api_key": SECRET}

        def get_index_meta(self):
            return {"embedding_model": {"api_key": SECRET},
                    "embedding_dim": "9" * 30}

        def dimension_distribution(self):
            return {8: "banana", "x": 3, -1: 2, 16: 5}

    svc = KnowledgeDocumentService(
        vector_store=Store(), embedder=Embedder())
    status = svc.status()
    assert SECRET not in repr(status)
    assert status["embedding_mode"] == "configured"
    assert status["vectors"] == 0
    assert status["dimensions"] == {"16": 5}
    assert status["vector_backend"] == "local_sqlite"

    class ListMetaStore(Store):
        def get_index_meta(self):
            return [SECRET]

        def dimension_distribution(self):
            return "banana"

    svc = KnowledgeDocumentService(
        vector_store=ListMetaStore(), embedder=Embedder())
    status = svc.status()
    assert SECRET not in repr(status)
    assert status["dimensions"] == {}


def test_gateway_inner_shapes_bounded():
    with pytest.raises(ValidationError):
        XlsxRequest(sheets=[{"name": "A", "rows": [[1]] * 5001}])
    with pytest.raises(ValidationError):
        XlsxRequest(sheets=[{"name": "A", "rows": [[1] * 65]}])
    with pytest.raises(ValidationError):
        XlsxRequest(sheets=[{"name": "A", "rows": [["y" * 5001]]}])
    with pytest.raises(ValidationError):
        PptxRequest(title="t", slides=[
            {"title": "s", "bullets": ["x"] * 51}])
    with pytest.raises(ValidationError):
        PptxRequest(title="t", slides=[
            {"title": "s", "bullets": ["y" * 5001]}])
    # Within-limit shapes still accepted, garbage shapes left
    # for the generate judgement (400), not a validator crash.
    XlsxRequest(sheets=[{"name": "A", "rows": [[1]] * 5000}])
    XlsxRequest(sheets=[{"name": {"x": 1}, "rows": "ab"}])
    PptxRequest(title="t", slides=[{"title": "s", "bullets": "ab"}])
