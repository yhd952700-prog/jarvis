"""Closure next19: adoc API + patrol text libraries batch 2 entry.

Half-finished honesty: API connected != frontend clickable != repayment.
frontend_connected semantic total since b358 entry landed.
Remaining patrol libraries still have no daily entry -- owed.
"""
import random

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.real_jobs_api import router as jobs_router
from src.gateway.text_tools_api import router as text_router


def _client(router):
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_adoc_connected_catalog_complete(tmp_path):
    c = _client(jobs_router)
    body = c.get("/v1/real-jobs/catalog").json()
    assert body["api_pending"] == 0, body
    assert body["api_connected"] == body["total"] >= 85
    assert body["frontend_connected"] == body["total"]
    src = tmp_path / "我的文稿"
    src.mkdir()
    (src / "a.adoc").write_text(
        "= SECRET标题\n\n== SECRET章节\n\n正文 SECRET\n", encoding="utf-8")
    (src / "bad.adoc").write_bytes(b"\xff\xfe\x00bad")
    out = tmp_path / "out.csv"
    r = c.post("/v1/real-jobs/run/adoc-to-csv",
               json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert "SECRET" not in out.read_text(encoding="utf-8")
    r = c.post("/v1/real-jobs/run/adoc-to-csv",
               json={"src": str(src), "out": str(src / "x.csv")})
    assert r.status_code == 400, r.text
    r = c.post("/v1/real-jobs/run/nope-to-csv",
               json={"src": str(src), "out": str(out)})
    assert r.status_code == 404, r.text


def test_text_tools_batch2_catalog_honest():
    body = _client(text_router).get("/v1/text-tools/catalog").json()
    assert body["total"] >= 19  # catalog grows; exact count in newest guard
    assert body["api_connected"] == body["total"]
    assert body["api_pending"] == 0
    assert body["frontend_connected"] == body["total"]
    ids = {t["id"] for t in body["tools"]}
    assert {"grapheme-split", "code-highlight", "css-parse"} <= ids
    for tool in body["tools"]:
        assert tool["api_connected"] is True
        assert tool["frontend_connected"] is True


def test_text_tools_batch2_real_runs():
    c = _client(text_router)
    r = c.post("/v1/text-tools/run/grapheme-split",
               json={"text": "a🇨🇳b"})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["clusters"] == ["a", "🇨🇳", "b"]
    assert r.json()["result"]["count"] == 3
    r = c.post("/v1/text-tools/run/code-highlight",
               json={"text": "x = 1\n", "options": {"language": "python"}})
    assert r.status_code == 200, r.text
    tokens = r.json()["result"]["tokens"]
    assert "".join(t["text"] for t in tokens) == "x = 1\n"
    r = c.post("/v1/text-tools/run/code-highlight",
               json={"text": "x", "options": {"language": "nope-lang"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/css-parse",
               json={"text": ".a { color: red; }"})
    assert r.status_code == 200, r.text
    rules = r.json()["result"]["rules"]
    assert rules and rules[0]["declarations"]
    r = c.post("/v1/text-tools/run/nope-tool", json={"text": "x"})
    assert r.status_code == 404, r.text


def test_blind_draw_seed20261229():
    rng = random.Random(20261229)
    c = _client(text_router)
    tools = ["grapheme-split", "code-highlight", "css-parse"]
    picked = rng.choice(tools)
    payloads = {
        "grapheme-split": {"text": "你好世界"},
        "code-highlight": {"text": "print(1)\n",
                           "options": {"language": "python"}},
        "css-parse": {"text": "p { margin: 0; }"},
    }
    r = c.post("/v1/text-tools/run/" + picked, json=payloads[picked])
    assert r.status_code == 200, (picked, r.text)
