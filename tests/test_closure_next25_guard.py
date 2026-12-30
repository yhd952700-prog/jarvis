"""Closure next25: patrol text libraries batch 7 entry.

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


def test_text_tools_batch7_catalog_honest():
    body = _client().get("/v1/text-tools/catalog").json()
    assert body["total"] >= 22
    assert body["api_connected"] == body["total"]
    assert body["api_pending"] == 0
    assert body["frontend_connected"] == body["total"]
    ids = {t["id"] for t in body["tools"]}
    assert {"json-query", "domain-split", "base58-codec"} <= ids
    for tool in body["tools"]:
        assert tool["api_connected"] is True
        assert tool["frontend_connected"] is True


def test_text_tools_batch7_real_runs():
    c = _client()
    r = c.post("/v1/text-tools/run/json-query",
               json={"text": '{"订单": [{"id": 42}, {"id": 7}]}',
                     "options": {'expression': '"订单"[*].id'}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["value"] == [42, 7]
    r = c.post("/v1/text-tools/run/json-query",
               json={"text": "not json",
                     "options": {"expression": "a"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/json-query",
               json={"text": '{"a": 1}', "options": {"expression": "b"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/domain-split",
               json={"text": "https://www.example.co.uk/path"})
    assert r.status_code == 200, r.text
    parts = r.json()["result"]
    assert parts["domain"] == "example"
    assert parts["suffix"] == "co.uk"
    assert parts["registered_domain"] == "example.co.uk"
    r = c.post("/v1/text-tools/run/domain-split",
               json={"text": "has space.example.com"})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/base58-codec",
               json={"text": "贾维斯干活"})
    assert r.status_code == 200, r.text
    encoded = r.json()["result"]["text"]
    assert encoded and " " not in encoded
    r = c.post("/v1/text-tools/run/base58-codec",
               json={"text": encoded, "options": {"mode": "decode"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["text"] == "贾维斯干活"
    r = c.post("/v1/text-tools/run/base58-codec",
               json={"text": "0OIl-not-base58",
                     "options": {"mode": "decode"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/base58-codec",
               json={"text": "x", "options": {"mode": "nope"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/nope-tool", json={"text": "x"})
    assert r.status_code == 404, r.text


def test_blind_draw_seed20261229():
    rng = random.Random(20261229)
    c = _client()
    tools = ["json-query", "domain-split", "base58-codec"]
    picked = rng.choice(tools)
    payloads = {
        "json-query": {"text": '{"a": 3}',
                       "options": {"expression": "a"}},
        "domain-split": {"text": "sub.example.com"},
        "base58-codec": {"text": "hello"},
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
