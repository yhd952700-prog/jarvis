"""Text-tools panel entry contract: every tool ships a runnable example.

Line2 generic panel prefills example_text/example_options and shows
text_placeholder; the example must actually run through the endpoint.
Tools whose declared library is absent in this environment are skipped
by name (503 honest, never 500); full-deps CI must run every example.
Panel landed b358 (frontend_connected=total); real backend cutover still owed.
"""
import importlib.util

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.text_tools_api import router

# tool -> import module of its declared library
_LIB = {
    "language-detect": "py3langid", "emoji-list": "emoji",
    "kana-convert": "jaconv", "cron-describe": "cron_descriptor",
    "grapheme-split": "uniseg", "code-highlight": "pygments",
    "css-parse": "tinycss2", "slug-text": "slugify",
    "pinyin-convert": "pypinyin", "fuzzy-match": "rapidfuzz",
    "text-repair": "ftfy", "english-inflect": "inflect",
    "phonetic-code": "jellyfish", "natural-sort": "natsort",
    "safe-filename": "pathvalidate", "duration-parse": "pytimeparse2",
    "human-format": "humanize", "keyword-extract": "flashtext",
    "template-extract": "parse", "json-query": "jmespath",
    "domain-split": "tldextract", "base58-codec": "base58",
    "language-tag": "langcodes", "sql-summary": "sqlparse",
    "hijri-calendar": "hijridate", "css-color": "webcolors",
    "geo-distance": "geographiclib", "utm-convert": "utm",
    "sun-times": "astral", "holiday-calendar": "holidays",
    "locale-format": "babel", "word-stem": "snowballstemmer",
    "unit-convert": "pint", "data-diff": "deepdiff",
}


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app, raise_server_exceptions=False)


def test_every_tool_example_runs_via_entry():
    body = _client().get("/v1/text-tools/catalog").json()
    assert body["total"] == len(body["tools"]) >= 34
    assert body["api_pending"] == 0
    assert body["frontend_connected"] == body["total"]  # b358 panel
    ran, skipped = [], []
    for tool in body["tools"]:
        entry = tool["frontend_entry"]
        assert entry["text_placeholder"], tool["id"]
        assert entry["example_text"], tool["id"]
        assert isinstance(entry["example_options"], dict), tool["id"]
        lib = _LIB[tool["id"]]
        r = _client().post(entry["endpoint"], json={
            "text": entry["example_text"],
            "options": entry["example_options"]})
        if importlib.util.find_spec(lib) is None:
            # absent library: honest 503/400, never bare 500, named skip
            assert r.status_code in (400, 503), (tool["id"], r.text)
            skipped.append(tool["id"])
            continue
        assert r.status_code == 200, (tool["id"], r.text)
        assert r.json()["tool"] == tool["id"]
        assert r.json()["result"] is not None
        ran.append(tool["id"])
    assert len(ran) + len(skipped) == body["total"]
    if not skipped:
        assert len(ran) == body["total"]
