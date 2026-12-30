"""Closure next24: patrol text libraries batch 6 entry.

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


def test_text_tools_batch6_catalog_honest():
    body = _client().get("/v1/text-tools/catalog").json()
    assert body["total"] >= 19  # catalog grows; exact count in newest guard
    assert body["api_connected"] == body["total"]
    assert body["api_pending"] == 0
    assert body["frontend_connected"] == body["total"]
    ids = {t["id"] for t in body["tools"]}
    assert {"human-format", "keyword-extract",
            "template-extract"} <= ids
    for tool in body["tools"]:
        assert tool["api_connected"] is True
        assert tool["frontend_connected"] is True


def test_text_tools_batch6_real_runs():
    c = _client()
    r = c.post("/v1/text-tools/run/human-format",
               json={"text": "13758635"})
    assert r.status_code == 200, r.text
    assert "MiB" in r.json()["result"]["text"]
    r = c.post("/v1/text-tools/run/human-format",
               json={"text": "not-a-number"})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/human-format",
               json={"text": "-5"})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/keyword-extract",
               json={"text": "贾维斯帮 Hughes 干活，贾维斯认真",
                     "options": {"keywords": ["贾维斯", "Hughes"]}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["keywords"] == ["贾维斯", "Hughes", "贾维斯"]
    r = c.post("/v1/text-tools/run/keyword-extract",
               json={"text": "hello world",
                     "options": {"keywords": {"greeting": ["hello"]},
                                 "mode": "replace"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["text"] == "greeting world"
    r = c.post("/v1/text-tools/run/keyword-extract",
               json={"text": "hello", "options": {"keywords": []}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/template-extract",
               json={"text": "订单 42 金额 9.5",
                     "options": {"template": "订单 {id:d} 金额 {amount:f}"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["fields"] == {"id": 42, "amount": 9.5}
    r = c.post("/v1/text-tools/run/template-extract",
               json={"text": "完全对不上",
                     "options": {"template": "订单 {id:d}"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/nope-tool", json={"text": "x"})
    assert r.status_code == 404, r.text


def test_blind_draw_seed20261229():
    rng = random.Random(20261229)
    c = _client()
    tools = ["human-format", "keyword-extract", "template-extract"]
    picked = rng.choice(tools)
    payloads = {
        "human-format": {"text": "2048"},
        "keyword-extract": {"text": "贾维斯干活",
                            "options": {"keywords": ["贾维斯"]}},
        "template-extract": {"text": "报告 7",
                             "options": {"template": "报告 {n:d}"}},
    }
    r = c.post("/v1/text-tools/run/" + picked, json=payloads[picked])
    assert r.status_code == 200, (picked, r.text)


def test_real_jobs_catalog_still_complete():
    from src.gateway.real_jobs_api import router as jobs_router

    app = FastAPI()
    app.include_router(jobs_router)
    body = TestClient(app).get("/v1/real-jobs/catalog").json()
    assert body["api_pending"] == 0, body
    assert body["api_connected"] == body["total"] >= 90
    assert body["frontend_connected"] == body["total"]
