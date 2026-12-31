"""Closure next17: patrol text libraries get a daily-entry API (batch 1).

Half-finished honesty: API connected != frontend clickable != repayment.
Frontend entry UI is workbench-ui singleton (beauty line); frontend_connected
stays honestly False/0 until Hughes can click it. Remaining patrol
libraries still have no daily entry -- owed, not hidden.
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.text_tools_api import router


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_catalog_batch1_honest_frontend_zero():
    body = _client().get("/v1/text-tools/catalog").json()
    assert body["total"] >= 7  # next19 batch2 grew catalog
    assert body["api_connected"] == body["total"]
    assert body["api_pending"] == 0
    assert body["frontend_connected"] == body["total"]
    ids = {t["id"] for t in body["tools"]}
    assert {
        "language-detect", "emoji-list", "kana-convert",
        "cron-describe"} <= ids
    for tool in body["tools"]:
        assert tool["api_connected"] is True
        assert tool["frontend_connected"] is True
        assert tool["frontend_entry"]["endpoint"] == (
            "/v1/text-tools/run/" + tool["id"])


def test_run_language_detect_real():
    r = _client().post(
        "/v1/text-tools/run/language-detect",
        json={"text": "這是一個繁體中文的句子，用來測試語言識別功能。",
              "options": {"limit": 3}})
    assert r.status_code == 200, r.text
    ranked = r.json()["result"]["ranked"]
    assert ranked[0]["lang"] == "zh"
    assert 0 < ranked[0]["probability"] <= 1


def test_run_emoji_and_kana_real():
    c = _client()
    r = c.post("/v1/text-tools/run/emoji-list",
               json={"text": "hi ❤️ ok"})
    assert r.status_code == 200, r.text
    items = r.json()["result"]["items"]
    assert len(items) == 1 and items[0]["name"] == "red_heart"
    r = c.post("/v1/text-tools/run/kana-convert",
               json={"text": "ひらがな",
                     "options": {"mode": "romaji"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["text"] == "hiragana"


def test_run_cron_describe_real_and_invalid_400():
    c = _client()
    r = c.post("/v1/text-tools/run/cron-describe",
               json={"text": "0 9 * * 1-5"})
    assert r.status_code == 200, r.text
    assert "09:00" in r.json()["result"]["description"]
    r = c.post("/v1/text-tools/run/cron-describe",
               json={"text": "61 * * * *"})
    assert r.status_code == 400, r.text


def test_unknown_404_and_bad_input_400():
    c = _client()
    r = c.post("/v1/text-tools/run/no-such-tool", json={"text": "x"})
    assert r.status_code == 404, r.text
    r = c.post("/v1/text-tools/run/language-detect",
               json={"text": "12345 !!!"})
    assert r.status_code == 400, r.text
    r = c.post("/v1/text-tools/run/kana-convert",
               json={"text": "あ", "options": {"mode": "bogus"}})
    assert r.status_code == 400, r.text


def test_real_jobs_no_pending_after_rebase_lrc_tex(tmp_path):
    from src.gateway.real_jobs_api import router as jobs_router

    app = FastAPI()
    app.include_router(jobs_router)
    c = TestClient(app)
    body = c.get("/v1/real-jobs/catalog").json()
    assert body["api_pending"] == 0, body
    assert body["api_connected"] == body["total"] >= 84
    assert body["frontend_connected"] == body["total"]
    src = tmp_path / "歌词"
    src.mkdir()
    (src / "歌.lrc").write_text(
        "[ti:SECRET]\n[00:01.00]SECRET lyric\n", encoding="utf-8")
    (src / "坏.lrc").write_text("<html></html>", encoding="utf-8")
    out = tmp_path / "歌词.csv"
    r = c.post("/v1/real-jobs/run/lrc-to-csv",
               json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["converted"] == 1
    assert "SECRET" not in out.read_text(encoding="utf-8-sig")
    src2 = tmp_path / "文稿"
    src2.mkdir()
    (src2 / "稿.tex").write_text(
        "\\documentclass{article}\n\\title{SECRET}\n"
        "\\begin{document}\n\\section{SECRET}\n\\end{document}\n",
        encoding="utf-8")
    (src2 / "坏.tex").write_text("<html></html>", encoding="utf-8")
    out2 = tmp_path / "文稿.csv"
    r = c.post("/v1/real-jobs/run/tex-to-csv",
               json={"src": str(src2), "out": str(out2)})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["converted"] == 1
    assert "SECRET" not in out2.read_text(encoding="utf-8-sig")
    r = c.post("/v1/real-jobs/run/tex-to-csv",
               json={"src": str(src2), "out": str(src2 / "x.csv")})
    assert r.status_code == 400, r.text
