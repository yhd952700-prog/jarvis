"""Closure next26: patrol text libraries batch 8 entry.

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


def test_text_tools_batch8_catalog_honest():
    body = _client().get("/v1/text-tools/catalog").json()
    assert body["total"] >= 25
    assert body["api_connected"] == body["total"]
    assert body["api_pending"] == 0
    assert body["frontend_connected"] == body["total"]
    ids = {t["id"] for t in body["tools"]}
    assert {"language-tag", "sql-summary", "hijri-calendar"} <= ids
    for tool in body["tools"]:
        assert tool["api_connected"] is True
        assert tool["frontend_connected"] is True


def test_text_tools_batch8_real_runs():
    c = _client()
    r = c.post("/v1/text-tools/run/language-tag",
               json={"text": "zh-hans-cn"})
    assert r.status_code == 200, r.text
    info = r.json()["result"]
    assert info["standardized"] == "zh-Hans-CN"
    assert info["language"] == "zh"
    assert info["script"] == "Hans"
    assert info["territory"] == "CN"
    r = c.post("/v1/text-tools/run/language-tag",
               json={"text": "not a tag !!"})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/sql-summary",
               json={"text": "SELECT '秘密;值' FROM t; -- 注\n"
                             "INSERT INTO t VALUES (1);"})
    assert r.status_code == 200, r.text
    summary = r.json()["result"]
    assert summary["statement_count"] == 2
    assert summary["types"] == ["SELECT", "INSERT"]
    assert summary["string_literal_count"] == 1
    assert "秘密" not in r.text
    r = c.post("/v1/text-tools/run/sql-summary",
               json={"text": "-- only a comment"})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/hijri-calendar",
               json={"text": "2026-12-30"})
    assert r.status_code == 200, r.text
    hijri = r.json()["result"]["hijri"]
    assert 1343 <= hijri["year"] <= 1500
    r = c.post("/v1/text-tools/run/hijri-calendar",
               json={"text": "%04d-%02d-%02d" % (hijri["year"],
                                                 hijri["month"],
                                                 hijri["day"]),
                     "options": {"mode": "hijri"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["gregorian"] == {
        "year": 2026, "month": 12, "day": 30}
    r = c.post("/v1/text-tools/run/hijri-calendar",
               json={"text": "1900-01-01"})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/hijri-calendar",
               json={"text": "2026/12/30"})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/hijri-calendar",
               json={"text": "2026-12-30", "options": {"mode": "nope"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/nope-tool", json={"text": "x"})
    assert r.status_code == 404, r.text


def test_blind_draw_seed20261229():
    rng = random.Random(20261229)
    c = _client()
    tools = ["language-tag", "sql-summary", "hijri-calendar"]
    picked = rng.choice(tools)
    payloads = {
        "language-tag": {"text": "en-us"},
        "sql-summary": {"text": "SELECT 1;"},
        "hijri-calendar": {"text": "2026-01-01"},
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
