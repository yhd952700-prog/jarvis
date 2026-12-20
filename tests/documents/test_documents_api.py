"""文档/语音深化 API 面验证：端点真出文件、错误人话、Space 门在位。"""

from __future__ import annotations

import io

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.gateway.documents import router as documents_router
from src.gateway.voice import router as voice_router


def _context():
    from src.kernels.identity import _accounts

    node = _accounts.AccountNode(
        principal="root", parent_id=None, depth=0, root_id="root"
    )
    return AccountContext(principal="root", node=node, subtree=("root",))


@pytest.fixture()
def client():
    app = FastAPI()
    app.include_router(documents_router)
    app.include_router(voice_router)
    app.dependency_overrides[require_write_account_principal] = _context
    app.dependency_overrides[require_account_principal] = _context
    return TestClient(app, raise_server_exceptions=False)


def test_pdf_endpoint_downloads_openable_pdf(client):
    resp = client.post(
        "/v1/documents/pdf",
        json={"title": "报告", "paragraphs": ["正文"], "table": [["a", "1"]]},
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/pdf")
    assert resp.content.startswith(b"%PDF")
    from pypdf import PdfReader

    assert len(PdfReader(io.BytesIO(resp.content)).pages) >= 1


def test_xlsx_and_pptx_endpoints(client):
    resp = client.post(
        "/v1/documents/xlsx",
        json={"sheets": [{"name": "s", "rows": [[1, 2, "=A1+B1"]]}]},
    )
    assert resp.status_code == 200
    from openpyxl import load_workbook

    assert load_workbook(io.BytesIO(resp.content))["s"]["C1"].value == "=A1+B1"

    resp = client.post(
        "/v1/documents/pptx",
        json={"title": "T", "slides": [{"title": "S", "bullets": ["b"]}]},
    )
    assert resp.status_code == 200
    from pptx import Presentation

    assert len(Presentation(io.BytesIO(resp.content)).slides) == 2


def test_documents_bad_input_is_400_not_500(client):
    resp = client.post(
        "/v1/documents/xlsx",
        json={"sheets": [{"name": "a/b", "rows": []}]},
    )
    assert resp.status_code == 400


def test_voice_deep_status_and_diarize_honest_503(client, monkeypatch, tmp_path):
    monkeypatch.setenv(
        "JARVIS_DIARIZATION_SEGMENTATION_MODEL", str(tmp_path / "no.onnx")
    )
    monkeypatch.setenv(
        "JARVIS_DIARIZATION_EMBEDDING_MODEL", str(tmp_path / "no2.onnx")
    )
    resp = client.get("/v1/voice/deep/status")
    assert resp.status_code == 200
    body = resp.json()
    assert body["diarization"]["available"] is False
    assert body["translation"]["tier"] == "model-gateway"

    resp = client.post(
        "/v1/voice/diarize",
        files={"file": ("a.wav", b"RIFFfake", "audio/wav")},
    )
    assert resp.status_code == 503
    assert resp.json()["detail"]["install_hint"]


def test_voice_translate_unconfigured_honest_503(client, monkeypatch):
    import src.model_hub.runtime as runtime

    monkeypatch.setattr(runtime, "provider_for_agent", lambda agent_id="": None)
    resp = client.post(
        "/v1/voice/translate",
        json={"text": "你好", "target_language": "en"},
    )
    assert resp.status_code == 503
