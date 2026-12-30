"""Closure next22: textile API + patrol text libraries batch 4 entry.

Half-finished honesty: API connected != frontend clickable != repayment.
frontend_connected semantic total since b358 entry landed.
Remaining patrol libraries still have no daily entry -- owed.
"""
import random

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.text_tools_api import router as text_router


def _client():
    app = FastAPI()
    app.include_router(text_router)
    return TestClient(app)


def test_text_tools_batch4_catalog_honest():
    body = _client().get("/v1/text-tools/catalog").json()
    assert body["total"] >= 19  # catalog grows; exact count in newest guard
    assert body["api_connected"] == body["total"]
    assert body["api_pending"] == 0
    assert body["frontend_connected"] == body["total"]
    ids = {t["id"] for t in body["tools"]}
    assert {"text-repair", "english-inflect", "phonetic-code"} <= ids
    for tool in body["tools"]:
        assert tool["api_connected"] is True
        assert tool["frontend_connected"] is True


def test_text_tools_batch4_real_runs():
    c = _client()
    r = c.post("/v1/text-tools/run/text-repair",
               json={"text": "cafÃ© â€“ Jarvis"})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["text"] == "café – Jarvis"
    r = c.post("/v1/text-tools/run/text-repair", json={"text": "   "})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/english-inflect",
               json={"text": "child"})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["plural"] == "children"
    r = c.post("/v1/text-tools/run/english-inflect",
               json={"text": "children", "options": {"mode": "singular"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["singular"] == "child"
    r = c.post("/v1/text-tools/run/english-inflect",
               json={"text": "2026", "options": {"mode": "number-words"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["words"] == (
        "two thousand and twenty-six")
    r = c.post("/v1/text-tools/run/english-inflect",
               json={"text": "child", "options": {"mode": "nope"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/phonetic-code",
               json={"text": "Jarvis"})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["code"] == "J612"
    r = c.post("/v1/text-tools/run/phonetic-code",
               json={"text": "Jarvis",
                     "options": {"algorithm": "metaphone"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["code"] == "JRFS"
    r = c.post("/v1/text-tools/run/phonetic-code",
               json={"text": "123"})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/nope-tool", json={"text": "x"})
    assert r.status_code == 404, r.text


def test_blind_draw_seed20261229():
    rng = random.Random(20261229)
    c = _client()
    tools = ["text-repair", "english-inflect", "phonetic-code"]
    picked = rng.choice(tools)
    payloads = {
        "text-repair": {"text": "cafÃ©"},
        "english-inflect": {"text": "person"},
        "phonetic-code": {"text": "Hughes"},
    }
    r = c.post("/v1/text-tools/run/" + picked, json=payloads[picked])
    assert r.status_code == 200, (picked, r.text)


def test_textile_connected_catalog_complete(tmp_path):
    from src.gateway.real_jobs_api import router as jobs_router

    app = FastAPI()
    app.include_router(jobs_router)
    c = TestClient(app)
    body = c.get("/v1/real-jobs/catalog").json()
    assert body["api_pending"] == 0, body
    assert body["api_connected"] == body["total"] >= 88
    assert body["frontend_connected"] == body["total"]
    src = tmp_path / "我的文稿"
    src.mkdir()
    (src / "a.textile").write_text(
        "h1. SECRET标题\n\n正文 SECRET\n", encoding="utf-8")
    (src / "bad.textile").write_bytes(b"\xff\xfe\x00bad")
    out = tmp_path / "out.csv"
    r = c.post("/v1/real-jobs/run/textile-to-csv",
               json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert "SECRET" not in out.read_text(encoding="utf-8")
    r = c.post("/v1/real-jobs/run/textile-to-csv",
               json={"src": str(src), "out": str(src / "x.csv")})
    assert r.status_code == 400, r.text
