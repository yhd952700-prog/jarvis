"""Closure next5: fourth batch of real jobs API-connected (36 -> 48).

Half-finished honesty: API connected != frontend clickable != repayment.
Catalog must mark the new batch connected and run_job must truly run
them in isolated temp dirs; still-pending jobs stay honest 501.
"""
import zipfile

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.real_jobs_api import router

NEW_BATCH = [
    "opml-to-csv", "mbox-to-csv", "tsv-to-csv", "epub-to-csv",
    "wav-to-csv", "tar-to-csv", "zip-to-csv", "cert-to-csv",
    "shortcut-to-csv", "env-to-csv", "desktop-to-csv", "reg-to-csv",
]


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_catalog_fourth_batch_connected():
    body = _client().get("/v1/real-jobs/catalog").json()
    by_id = {j["id"]: j for j in body["jobs"]}
    for job_id in NEW_BATCH:
        assert by_id[job_id]["api_connected"] is True, job_id
        assert by_id[job_id]["frontend_connected"] is True, job_id
    assert body["api_connected"] >= 48
    assert body["frontend_connected"] == body["total"]
    assert by_id["xspf-to-csv"]["api_connected"] is True  # next7 final batch


def test_run_opml_and_tsv_real(tmp_path):
    src = tmp_path / "opml"
    src.mkdir()
    (src / "订阅.opml").write_text(
        '<?xml version="1.0"?><opml version="2.0"><body>'
        '<outline text="甲源" xmlUrl="https://example.com/feed"/>'
        "</body></opml>", encoding="utf-8")
    out = tmp_path / "订阅.csv"
    r = _client().post("/v1/real-jobs/run/opml-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert "甲源" in out.read_text(encoding="utf-8-sig")

    src2 = tmp_path / "tsv"
    src2.mkdir()
    (src2 / "名单.tsv").write_text("名\t数\n乙\t2\n", encoding="utf-8")
    out2 = tmp_path / "名单.csv"
    r = _client().post("/v1/real-jobs/run/tsv-to-csv",
                       json={"src": str(src2), "out": str(out2)})
    assert r.status_code == 200, r.text
    assert "乙" in out2.read_text(encoding="utf-8-sig")


def test_run_zip_and_env_real_no_secret_leak(tmp_path):
    src = tmp_path / "zip"
    src.mkdir()
    with zipfile.ZipFile(src / "包.zip", "w") as z:
        z.writestr("甲.txt", "内容")
    out = tmp_path / "包.csv"
    r = _client().post("/v1/real-jobs/run/zip-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert out.exists() and out.stat().st_size > 0

    src2 = tmp_path / "env"
    src2.mkdir()
    (src2 / "配置.env").write_text("MY_KEY=SECRETVALUE123\n", encoding="utf-8")
    out2 = tmp_path / "键.csv"
    r = _client().post("/v1/real-jobs/run/env-to-csv",
                       json={"src": str(src2), "out": str(out2)})
    assert r.status_code == 200, r.text
    text = out2.read_text(encoding="utf-8-sig")
    assert "MY_KEY" in text and "SECRETVALUE123" not in text
