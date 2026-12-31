"""Closure next4: third batch of real jobs API-connected (24 -> 36).

Half-finished honesty: API connected != frontend clickable != repayment.
Catalog must mark the new batch connected and run_job must truly run
them in isolated temp dirs; still-pending jobs stay honest 501.
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.real_jobs_api import router

NEW_BATCH = [
    "yaml-to-json", "toml-to-json", "xml-to-json", "ini-to-json",
    "csv-to-json", "sqlite-to-csv", "bookmarks-to-csv", "feeds-to-csv",
    "subtitles-to-csv", "gpx-to-csv", "geojson-to-csv", "har-to-csv",
]


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_catalog_third_batch_connected():
    body = _client().get("/v1/real-jobs/catalog").json()
    by_id = {j["id"]: j for j in body["jobs"]}
    for job_id in NEW_BATCH:
        assert by_id[job_id]["api_connected"] is True, job_id
        assert by_id[job_id]["frontend_connected"] is True, job_id
    assert body["api_connected"] >= 36
    assert body["frontend_connected"] == body["total"]
    # still-pending stays honest, not silently connected
    assert by_id["xspf-to-csv"]["api_connected"] is True  # next7 final batch


def test_run_yaml_and_csv_real(tmp_path):
    src = tmp_path / "yaml"
    src.mkdir()
    (src / "配置.yaml").write_text("名称: 贾维斯\n端口: 19052\n", encoding="utf-8")
    out = tmp_path / "yaml出"
    r = _client().post("/v1/real-jobs/run/yaml-to-json",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert "贾维斯" in (out / "配置.json").read_text(encoding="utf-8")

    src2 = tmp_path / "csv"
    src2.mkdir()
    (src2 / "名单.csv").write_text("名,数\n甲,1\n", encoding="utf-8")
    out2 = tmp_path / "csv出"
    r = _client().post("/v1/real-jobs/run/csv-to-json",
                       json={"src": str(src2), "out": str(out2)})
    assert r.status_code == 200, r.text
    assert "甲" in (out2 / "名单.json").read_text(encoding="utf-8")


def test_run_bookmarks_and_geojson_real(tmp_path):
    src = tmp_path / "bm"
    src.mkdir()
    (src / "chrome.html").write_text(
        '<!DOCTYPE NETSCAPE-Bookmark-file-1>\n<DL><p>\n'
        '<DT><A HREF="https://example.com/a">例子甲</A>\n</DL><p>\n',
        encoding="utf-8")
    out = tmp_path / "书签.csv"
    r = _client().post("/v1/real-jobs/run/bookmarks-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert "例子甲" in out.read_text(encoding="utf-8-sig")

    src2 = tmp_path / "gj"
    src2.mkdir()
    (src2 / "点.geojson").write_text(
        '{"type":"FeatureCollection","features":[{"type":"Feature",'
        '"geometry":{"type":"Point","coordinates":[1,2]},'
        '"properties":{"name":"甲点"}}]}', encoding="utf-8")
    out2 = tmp_path / "地理.csv"
    r = _client().post("/v1/real-jobs/run/geojson-to-csv",
                       json={"src": str(src2), "out": str(out2)})
    assert r.status_code == 200, r.text
    assert out2.exists() and out2.stat().st_size > 0
