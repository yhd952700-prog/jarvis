"""Closure next7: final batch of real jobs API-connected (60 -> 70).

Half-finished honesty: API connected != frontend clickable != repayment.
Catalog must mark the final batch connected and run_job must truly run
them in isolated temp dirs; no honest-501 pending remains in catalog.
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.real_jobs_api import router

NEW_BATCH = [
    "xspf-to-csv", "xmp-to-csv", "fb2-to-csv", "osm-to-csv",
    "tmx-to-csv", "dae-to-csv", "gltf-to-csv", "obj-to-csv",
    "stl-to-csv", "ply-to-csv",
]


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_catalog_final_batch_connected():
    body = _client().get("/v1/real-jobs/catalog").json()
    by_id = {j["id"]: j for j in body["jobs"]}
    for job_id in NEW_BATCH:
        assert by_id[job_id]["api_connected"] is True, job_id
        assert by_id[job_id]["frontend_connected"] is True, job_id
    assert body["api_connected"] >= 70
    assert body["api_pending"] == body["total"] - body["api_connected"]
    assert body["frontend_connected"] == body["total"]


def test_run_xspf_and_obj_real_no_leak(tmp_path):
    src = tmp_path / "xspf"
    src.mkdir()
    (src / "歌单.xspf").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<playlist xmlns="http://xspf.org/ns/0/" version="1">'
        "<trackList><track><location>file:///secret/甲.mp3</location>"
        "<title>甲歌</title><duration>180000</duration></track>"
        "</trackList></playlist>", encoding="utf-8")
    out = tmp_path / "歌单.csv"
    r = _client().post("/v1/real-jobs/run/xspf-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    text = out.read_text(encoding="utf-8-sig")
    assert "甲歌" not in text and "secret" not in text

    src2 = tmp_path / "obj"
    src2.mkdir()
    (src2 / "模型.obj").write_text(
        "# SECRETNOTE\no 甲模型\nv 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n",
        encoding="utf-8")
    out2 = tmp_path / "模型.csv"
    r = _client().post("/v1/real-jobs/run/obj-to-csv",
                       json={"src": str(src2), "out": str(out2)})
    assert r.status_code == 200, r.text
    text2 = out2.read_text(encoding="utf-8-sig")
    assert "SECRETNOTE" not in text2 and "甲模型" not in text2


def test_run_gltf_and_ply_real(tmp_path):
    src = tmp_path / "gltf"
    src.mkdir()
    (src / "模型.gltf").write_text(
        '{"asset":{"version":"2.0","generator":"SECRETGEN"},'
        '"meshes":[{"name":"甲网格"}],"nodes":[{}],"scenes":[{}]}',
        encoding="utf-8")
    out = tmp_path / "模型.csv"
    r = _client().post("/v1/real-jobs/run/gltf-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    text = out.read_text(encoding="utf-8-sig")
    assert "SECRETGEN" not in text and "甲网格" not in text

    src2 = tmp_path / "ply"
    src2.mkdir()
    (src2 / "模型.ply").write_text(
        "ply\nformat ascii 1.0\ncomment SECRETNOTE\n"
        "element vertex 1\nproperty float x\nend_header\n0\n",
        encoding="utf-8")
    out2 = tmp_path / "多边形.csv"
    r = _client().post("/v1/real-jobs/run/ply-to-csv",
                       json={"src": str(src2), "out": str(out2)})
    assert r.status_code == 200, r.text
    assert "SECRETNOTE" not in out2.read_text(encoding="utf-8-sig")
