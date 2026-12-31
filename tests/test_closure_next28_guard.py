"""Closure next28: patrol libraries batch 10 entry.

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


def test_text_tools_batch10_catalog_honest():
    body = _client().get("/v1/text-tools/catalog").json()
    assert body["total"] >= 31
    assert body["api_connected"] == body["total"]
    assert body["api_pending"] == 0
    assert body["frontend_connected"] == body["total"]
    ids = {t["id"] for t in body["tools"]}
    assert {"sun-times", "holiday-calendar", "locale-format"} <= ids
    for tool in body["tools"]:
        assert tool["api_connected"] is True
        assert tool["frontend_connected"] is True


def test_text_tools_batch10_real_runs():
    c = _client()
    # Beijing sun times: dawn < sunrise < noon < sunset < dusk.
    r = c.post("/v1/text-tools/run/sun-times",
               json={"text": "39.9042,116.4074",
                     "options": {"date": "2026-12-30",
                                 "timezone": "Asia/Shanghai"}})
    assert r.status_code == 200, r.text
    result = r.json()["result"]
    ordered = [result[k] for k in
               ("dawn", "sunrise", "noon", "sunset", "dusk")]
    assert ordered == sorted(ordered), result
    assert 0 <= result["moon_phase"] < 30
    r = c.post("/v1/text-tools/run/sun-times",
               json={"text": "91,0",
                     "options": {"date": "2026-12-30",
                                 "timezone": "Asia/Shanghai"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/sun-times", json={"text": "0,0"})
    assert r.status_code == 400, r.text
    # CN Spring Festival 2026-02-17; a plain workday is not a holiday.
    r = c.post("/v1/text-tools/run/holiday-calendar",
               json={"text": "2026-02-17", "options": {"country": "CN"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["holiday"]
    r = c.post("/v1/text-tools/run/holiday-calendar",
               json={"text": "2026-12-30", "options": {"country": "CN"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["holiday"] is None
    r = c.post("/v1/text-tools/run/holiday-calendar",
               json={"text": "2026", "options": {"country": "US",
                                                 "mode": "year"}})
    assert r.status_code == 200, r.text
    days = r.json()["result"]["holidays"]
    assert any(d == "2026-07-04" for d, _name in days)
    r = c.post("/v1/text-tools/run/holiday-calendar",
               json={"text": "2026-01-01", "options": {"country": "XX"}})
    assert r.status_code == 400, r.text
    # Babel localized formatting, fail-closed on garbage.
    r = c.post("/v1/text-tools/run/locale-format",
               json={"text": "2026-12-30",
                     "options": {"mode": "date", "locale": "zh_CN"}})
    assert r.status_code == 200, r.text
    assert "2026" in r.json()["result"]["text"]
    r = c.post("/v1/text-tools/run/locale-format",
               json={"text": "1234.5",
                     "options": {"mode": "currency", "locale": "zh_CN",
                                 "currency": "CNY"}})
    assert r.status_code == 200, r.text
    assert "1,234.50" in r.json()["result"]["text"]
    r = c.post("/v1/text-tools/run/locale-format",
               json={"text": "1234567.89",
                     "options": {"mode": "decimal", "locale": "en_US"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["text"] == "1,234,567.89"
    r = c.post("/v1/text-tools/run/locale-format",
               json={"text": "2026-12-30",
                     "options": {"mode": "date", "locale": "xx_YY"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/nope-tool", json={"text": "x"})
    assert r.status_code == 404, r.text


def test_blind_draw_seed20261229():
    rng = random.Random(20261229)
    c = _client()
    tools = ["sun-times", "holiday-calendar", "locale-format"]
    picked = rng.choice(tools)
    payloads = {
        "sun-times": {"text": "0,0",
                      "options": {"date": "2026-12-30",
                                  "timezone": "UTC"}},
        "holiday-calendar": {"text": "2026-01-01",
                             "options": {"country": "HK"}},
        "locale-format": {"text": "2026-01-01",
                          "options": {"mode": "date",
                                      "locale": "en_US"}},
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
