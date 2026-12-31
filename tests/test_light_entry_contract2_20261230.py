"""98+34 entry contract honesty: per-item frontend_connected must
mirror api_connected, never hardcode True for an unconnected item
(panel would show clickable while run returns 501/404)."""
from src.gateway import real_jobs_api, text_tools_api


def test_real_jobs_frontend_connected_mirrors_api(monkeypatch):
    monkeypatch.delitem(real_jobs_api._RUNNERS, "freemind-to-csv")
    body = real_jobs_api.catalog()
    assert body["total"] == len(body["jobs"]) >= 98
    for j in body["jobs"]:
        assert j["frontend_connected"] == j["api_connected"]
    assert body["frontend_connected"] == sum(
        1 for j in body["jobs"] if j["frontend_connected"])


def test_text_tools_frontend_connected_mirrors_api(monkeypatch):
    monkeypatch.delitem(text_tools_api._RUNNERS, "word-stem")
    body = text_tools_api.get_catalog()
    assert body["total"] == len(body["tools"]) >= 34
    for t in body["tools"]:
        assert t["frontend_connected"] == t["api_connected"]
    assert body["frontend_connected"] == sum(
        1 for t in body["tools"] if t["frontend_connected"])
