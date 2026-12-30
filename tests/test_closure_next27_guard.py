"""Closure next27: patrol libraries batch 9 entry.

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


def test_text_tools_batch9_catalog_honest():
    body = _client().get("/v1/text-tools/catalog").json()
    assert body["total"] >= 28
    assert body["api_connected"] == body["total"]
    assert body["api_pending"] == 0
    assert body["frontend_connected"] == body["total"]
    ids = {t["id"] for t in body["tools"]}
    assert {"css-color", "geo-distance", "utm-convert"} <= ids
    for tool in body["tools"]:
        assert tool["api_connected"] is True
        assert tool["frontend_connected"] is True


def test_text_tools_batch9_real_runs():
    c = _client()
    r = c.post("/v1/text-tools/run/css-color", json={"text": "rebeccapurple"})
    assert r.status_code == 200, r.text
    info = r.json()["result"]
    assert info["name"] == "rebeccapurple"
    assert info["hex"] == "#663399"
    assert info["rgb"] == [102, 51, 153]
    r = c.post("/v1/text-tools/run/css-color", json={"text": "#f00"})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["name"] == "red"
    # HTML5 legacy parser must not invent a colour from arbitrary text.
    r = c.post("/v1/text-tools/run/css-color", json={"text": "chucknorris"})
    assert r.status_code == 400, r.text
    # Beijing -> Shanghai geodesic, roughly 1,067 km, bearing south-east.
    r = c.post("/v1/text-tools/run/geo-distance",
               json={"text": "39.9042,116.4074",
                     "options": {"other": "31.2304,121.4737"}})
    assert r.status_code == 200, r.text
    result = r.json()["result"]
    assert 1_000_000 < result["distance_m"] < 1_150_000
    assert 90 < result["bearing_deg"] < 180
    r = c.post("/v1/text-tools/run/geo-distance",
               json={"text": "91,0", "options": {"other": "0,0"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/geo-distance", json={"text": "0,0"})
    assert r.status_code == 400, r.text
    # UTM round-trip through the API.
    r = c.post("/v1/text-tools/run/utm-convert",
               json={"text": "39.9042,116.4074"})
    assert r.status_code == 200, r.text
    utm = r.json()["result"]
    assert utm["zone"] == 50
    assert utm["letter"] == "S"  # 32-40N band; T starts at 40N
    r = c.post("/v1/text-tools/run/utm-convert",
               json={"text": "%s,%s,%s,%s" % (
                   utm["easting"], utm["northing"],
                   utm["zone"], utm["letter"]),
                     "options": {"mode": "utm"}})
    assert r.status_code == 200, r.text
    back = r.json()["result"]
    assert abs(back["latitude"] - 39.9042) < 1e-6
    assert abs(back["longitude"] - 116.4074) < 1e-6
    r = c.post("/v1/text-tools/run/utm-convert", json={"text": "89,0"})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/utm-convert",
               json={"text": "39.9,116.4", "options": {"mode": "nope"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/nope-tool", json={"text": "x"})
    assert r.status_code == 404, r.text


def test_blind_draw_seed20261229():
    rng = random.Random(20261229)
    c = _client()
    tools = ["css-color", "geo-distance", "utm-convert"]
    picked = rng.choice(tools)
    payloads = {
        "css-color": {"text": "teal"},
        "geo-distance": {"text": "0,0", "options": {"other": "0,1"}},
        "utm-convert": {"text": "0,0"},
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
