"""Closure next29: patrol libraries batch 11 entry.

Half-finished honesty: API connected != frontend clickable != repayment.
frontend_connected semantic total since b358 entry landed.
Remaining patrol libraries still have no daily entry -- owed.
Semantic assertions only: no exact catalog count pin (count pins were
a CI-red root; connected==total is the invariant).
"""
import random

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.text_tools_api import router as text_router


def _client():
    app = FastAPI()
    app.include_router(text_router)
    return TestClient(app)


def test_text_tools_batch11_catalog_honest():
    body = _client().get("/v1/text-tools/catalog").json()
    assert body["total"] >= 34
    assert body["api_connected"] == body["total"]
    assert body["api_pending"] == 0
    assert body["frontend_connected"] == body["total"]
    ids = {t["id"] for t in body["tools"]}
    assert {"word-stem", "unit-convert", "data-diff"} <= ids
    for tool in body["tools"]:
        assert tool["api_connected"] is True
        assert tool["frontend_connected"] is True


def test_text_tools_batch11_real_runs():
    c = _client()
    # Snowball stemming, casefolded (RUNNING must not stay unstemmed).
    r = c.post("/v1/text-tools/run/word-stem",
               json={"text": "RUNNING runs happily"})
    assert r.status_code == 200, r.text
    result = r.json()["result"]
    assert result["language"] == "english"
    assert result["stems"][0] == result["stems"][1] == "run"
    r = c.post("/v1/text-tools/run/word-stem",
               json={"text": "running", "options": {"language": "xx"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/word-stem", json={"text": "  "})
    assert r.status_code == 400, r.text
    # Pint unit conversion: 1 km = 1000 m; incompatible dims fail closed.
    r = c.post("/v1/text-tools/run/unit-convert",
               json={"text": "1",
                     "options": {"from": "kilometer", "to": "meter"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["value"] == 1000.0
    r = c.post("/v1/text-tools/run/unit-convert",
               json={"text": "100",
                     "options": {"from": "degC", "to": "degF"}})
    assert r.status_code == 200, r.text
    assert abs(r.json()["result"]["value"] - 212.0) < 1e-9
    r = c.post("/v1/text-tools/run/unit-convert",
               json={"text": "1",
                     "options": {"from": "meter", "to": "kilogram"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/unit-convert", json={"text": "abc"})
    assert r.status_code == 400, r.text
    # DeepDiff structural diff of two JSON documents.
    r = c.post("/v1/text-tools/run/data-diff",
               json={"text": '{"a": 1, "b": [1, 2]}',
                     "options": {"other": {"a": 1, "b": [1, 3]}}})
    assert r.status_code == 200, r.text
    result = r.json()["result"]
    assert result["equal"] is False
    assert result["diff"]
    r = c.post("/v1/text-tools/run/data-diff",
               json={"text": '{"a": 1}', "options": {"other": {"a": 1}}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["equal"] is True
    r = c.post("/v1/text-tools/run/data-diff",
               json={"text": "not json", "options": {"other": {}}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/data-diff", json={"text": "{}"})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/nope-tool", json={"text": "x"})
    assert r.status_code == 404, r.text


def test_blind_draw_seed20261229():
    rng = random.Random(20261229)
    c = _client()
    tools = ["word-stem", "unit-convert", "data-diff"]
    picked = rng.choice(tools)
    payloads = {
        "word-stem": {"text": "connections connected"},
        "unit-convert": {"text": "2.5",
                         "options": {"from": "hour", "to": "minute"}},
        "data-diff": {"text": "[1, 2]",
                      "options": {"other": [1, 2, 3]}},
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
