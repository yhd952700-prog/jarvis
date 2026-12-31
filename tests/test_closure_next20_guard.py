"""Closure next20: patrol text libraries batch 3 entry + SBOM regen.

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


def test_text_tools_batch3_catalog_honest():
    body = _client().get("/v1/text-tools/catalog").json()
    assert body["total"] >= 19  # catalog grows; exact count in newest guard
    assert body["api_connected"] == body["total"]
    assert body["api_pending"] == 0
    assert body["frontend_connected"] == body["total"]
    ids = {t["id"] for t in body["tools"]}
    assert {"slug-text", "pinyin-convert", "fuzzy-match"} <= ids
    for tool in body["tools"]:
        assert tool["api_connected"] is True
        assert tool["frontend_connected"] is True


def test_text_tools_batch3_real_runs():
    c = _client()
    r = c.post("/v1/text-tools/run/slug-text",
               json={"text": "Héllo 我的 文件"})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["slug"] == "hello-wo-de-wen-jian"
    r = c.post("/v1/text-tools/run/slug-text", json={"text": "   "})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/pinyin-convert",
               json={"text": "贾维斯工作台"})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["pinyin"] == "jia wei si gong zuo tai"
    r = c.post("/v1/text-tools/run/pinyin-convert",
               json={"text": "中文", "options": {"mode": "initials"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["initials"] == "zw"
    r = c.post("/v1/text-tools/run/pinyin-convert",
               json={"text": "中文", "options": {"mode": "nope"}})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/fuzzy-match",
               json={"text": "jarvis",
                     "options": {"choices": ["jarvis", "banana"]}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["best"] == "jarvis"
    assert r.json()["result"]["score"] == 100.0
    r = c.post("/v1/text-tools/run/fuzzy-match",
               json={"text": "jarvis", "options": {"other": "jarvis"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["similarity"] == 100.0
    r = c.post("/v1/text-tools/run/fuzzy-match", json={"text": "jarvis"})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/nope-tool", json={"text": "x"})
    assert r.status_code == 404, r.text


def test_blind_draw_seed20261229():
    rng = random.Random(20261229)
    c = _client()
    tools = ["slug-text", "pinyin-convert", "fuzzy-match"]
    picked = rng.choice(tools)
    payloads = {
        "slug-text": {"text": "我的 文件 2026"},
        "pinyin-convert": {"text": "重庆银行"},
        "fuzzy-match": {"text": "hello",
                        "options": {"choices": ["hello", "world"]}},
    }
    r = c.post("/v1/text-tools/run/" + picked, json=payloads[picked])
    assert r.status_code == 200, (picked, r.text)


def test_org_connected_catalog_complete(tmp_path):
    from src.gateway.real_jobs_api import router as jobs_router

    app = FastAPI()
    app.include_router(jobs_router)
    c = TestClient(app)
    body = c.get("/v1/real-jobs/catalog").json()
    assert body["api_pending"] == 0, body
    assert body["api_connected"] == body["total"] >= 87
    assert body["frontend_connected"] == body["total"]
    src = tmp_path / "我的文稿"
    src.mkdir()
    (src / "a.org").write_text(
        "* SECRET标题\n正文 SECRET\n", encoding="utf-8")
    (src / "bad.org").write_bytes(b"\xff\xfe\x00bad")
    out = tmp_path / "out.csv"
    r = c.post("/v1/real-jobs/run/org-to-csv",
               json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert "SECRET" not in out.read_text(encoding="utf-8")
    r = c.post("/v1/real-jobs/run/org-to-csv",
               json={"src": str(src), "out": str(src / "x.csv")})
    assert r.status_code == 400, r.text
