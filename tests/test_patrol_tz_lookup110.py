"""Patrol takeover110: tzfpy timezone lookup single exit + entry guard."""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.common.tz_lookup import timezone_at
from src.gateway.text_tools_api import router


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app, raise_server_exceptions=False)


def test_timezone_at_known_places():
    assert timezone_at(39.9042, 116.4074) == "Asia/Shanghai"
    assert timezone_at(32.7157, -117.1611) == "America/Los_Angeles"
    assert timezone_at(51.5074, -0.1278) == "Europe/London"


def test_timezone_at_fail_closed():
    for bad in [(999, 0), (0, 999), (-91, 0), (0, 181),
                ("39", 116), (None, 0), (float("nan"), 0),
                (float("inf"), 0), (True, 0)]:
        assert timezone_at(*bad) is None, bad


def test_tz_lookup_entry_runs_and_fails_closed():
    c = _client()
    body = c.get("/v1/text-tools/catalog").json()
    tool = [t for t in body["tools"] if t["id"] == "tz-lookup"]
    assert len(tool) == 1 and tool[0]["library"] == "tzfpy"
    assert tool[0]["licence"] == "MIT"
    assert tool[0]["api_connected"] is True
    r = c.post("/v1/text-tools/run/tz-lookup",
               json={"text": "39.9042, 116.4074", "options": {}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["timezone"] == "Asia/Shanghai"
    for bad in ["hello", "999, 0", "", "39.9"]:
        r = c.post("/v1/text-tools/run/tz-lookup",
                   json={"text": bad, "options": {}})
        assert r.status_code == 400, (bad, r.status_code)
