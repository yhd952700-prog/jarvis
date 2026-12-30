"""Closure next23: patrol text libraries batch 5 entry.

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


def test_text_tools_batch5_catalog_honest():
    body = _client().get("/v1/text-tools/catalog").json()
    assert body["total"] >= 19  # catalog grows; exact count in newest guard
    assert body["api_connected"] == body["total"]
    assert body["api_pending"] == 0
    assert body["frontend_connected"] == body["total"]
    ids = {t["id"] for t in body["tools"]}
    assert {"natural-sort", "safe-filename", "duration-parse"} <= ids
    for tool in body["tools"]:
        assert tool["api_connected"] is True
        assert tool["frontend_connected"] is True


def test_text_tools_batch5_real_runs():
    c = _client()
    r = c.post("/v1/text-tools/run/natural-sort",
               json={"text": "file10.txt\nfile2.txt\n报告10.md\n报告2.md"})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["items"] == [
        "file2.txt", "file10.txt", "报告2.md", "报告10.md"]
    r = c.post("/v1/text-tools/run/natural-sort",
               json={"text": "x",
                     "options": {"items": ["a10", "a2", 3]}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/natural-sort", json={"text": "  \n "})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/safe-filename",
               json={"text": "CON.txt"})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["filename"] == "CON_.txt"
    r = c.post("/v1/text-tools/run/safe-filename",
               json={"text": "报告:2026/12?.md"})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["filename"] == "报告202612.md"
    r = c.post("/v1/text-tools/run/safe-filename", json={"text": "..."})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/duration-parse",
               json={"text": "1h30m"})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["seconds"] == 5400
    r = c.post("/v1/text-tools/run/duration-parse",
               json={"text": "2 days"})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["seconds"] == 172800
    r = c.post("/v1/text-tools/run/duration-parse",
               json={"text": "not a duration"})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/nope-tool", json={"text": "x"})
    assert r.status_code == 404, r.text


def test_blind_draw_seed20261229():
    rng = random.Random(20261229)
    c = _client()
    tools = ["natural-sort", "safe-filename", "duration-parse"]
    picked = rng.choice(tools)
    payloads = {
        "natural-sort": {"text": "b10\nb2"},
        "safe-filename": {"text": "贾维斯 工作台.html"},
        "duration-parse": {"text": "90min"},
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
