"""Closure next6: fifth batch of real jobs API-connected (48 -> 60).

Half-finished honesty: API connected != frontend clickable != repayment.
Catalog must mark the new batch connected and run_job must truly run
them in isolated temp dirs; still-pending jobs stay honest 501.
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.real_jobs_api import router

NEW_BATCH = [
    "service-to-csv", "cron-to-csv", "hosts-to-csv", "patch-to-csv",
    "log-to-csv", "torrent-to-csv", "cue-to-csv", "m3u-to-csv",
    "kml-to-csv", "svg-to-csv", "tcx-to-csv", "musicxml-to-csv",
]


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_catalog_fifth_batch_connected():
    body = _client().get("/v1/real-jobs/catalog").json()
    by_id = {j["id"]: j for j in body["jobs"]}
    for job_id in NEW_BATCH:
        assert by_id[job_id]["api_connected"] is True, job_id
        assert by_id[job_id]["frontend_connected"] is True, job_id
    assert body["api_connected"] >= 60
    assert body["frontend_connected"] == body["total"]
    assert by_id["xspf-to-csv"]["api_connected"] is True  # next7 final batch


def test_run_service_and_hosts_real_no_secret_leak(tmp_path):
    src = tmp_path / "svc"
    src.mkdir()
    (src / "甲.service").write_text(
        "[Unit]\nDescription=甲工人\n[Service]\n"
        "ExecStart=/usr/bin/run --token SECRETVALUE123\n",
        encoding="utf-8")
    out = tmp_path / "服务.csv"
    r = _client().post("/v1/real-jobs/run/service-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    text = out.read_text(encoding="utf-8-sig")
    assert "甲工人" in text and "SECRETVALUE123" not in text

    src2 = tmp_path / "hosts"
    src2.mkdir()
    (src2 / "hosts").write_text(
        "127.0.0.1 localhost # SECRETNOTE\n", encoding="utf-8")
    out2 = tmp_path / "主机.csv"
    r = _client().post("/v1/real-jobs/run/hosts-to-csv",
                       json={"src": str(src2), "out": str(out2)})
    assert r.status_code == 200, r.text
    text2 = out2.read_text(encoding="utf-8-sig")
    assert "localhost" in text2 and "SECRETNOTE" not in text2


def test_run_m3u_and_svg_real(tmp_path):
    src = tmp_path / "m3u"
    src.mkdir()
    (src / "歌单.m3u").write_text(
        "#EXTM3U\n#EXTINF:180,甲歌\n/music/甲.mp3\n", encoding="utf-8")
    out = tmp_path / "歌单.csv"
    r = _client().post("/v1/real-jobs/run/m3u-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert out.exists() and out.stat().st_size > 0

    src2 = tmp_path / "svg"
    src2.mkdir()
    (src2 / "图.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
        "<rect width=\"10\" height=\"10\"/></svg>", encoding="utf-8")
    out2 = tmp_path / "图.csv"
    r = _client().post("/v1/real-jobs/run/svg-to-csv",
                       json={"src": str(src2), "out": str(out2)})
    assert r.status_code == 200, r.text
    assert out2.exists() and out2.stat().st_size > 0
