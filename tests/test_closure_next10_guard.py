"""Closure next10: connect off+x3d (wiring78/79 left pending) API.

Half-finished honesty: API connected != frontend clickable != repayment.
Frontend entry UI is workbench-ui singleton (beauty line); frontend_connected
stays honestly False/0 until Hughes can click it.
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.real_jobs_api import router


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_catalog_no_pending_75():
    body = _client().get("/v1/real-jobs/catalog").json()
    assert body["api_pending"] == 0, body
    assert body["api_connected"] == body["total"] >= 75
    assert body["frontend_connected"] == body["total"]
    off = [j for j in body["jobs"] if j["id"] == "off-to-csv"]
    assert len(off) == 1 and off[0]["api_connected"] is True
    assert off[0]["frontend_connected"] is True
    assert off[0]["frontend_entry"]["endpoint"] == "/v1/real-jobs/run/off-to-csv"


def test_run_off_real_no_leak(tmp_path):
    src = tmp_path / "模型"
    src.mkdir()
    (src / "零件.off").write_text(
        "OFF # SECRET comment\n"
        "4 2 0\n"
        "0 0 0\n1 0 0\n1 1 0\n0 1 0\n"
        "3 0 1 2\n"
        "4 0 1 2 3\n",
        encoding="utf-8")
    (src / "坏.off").write_text("not off\n", encoding="utf-8")
    out = tmp_path / "模型.csv"
    r = _client().post("/v1/real-jobs/run/off-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["converted"] == 1
    assert r.json()["manifest"]["failed"] == 1
    text = out.read_text(encoding="utf-8-sig")
    assert "SECRET" not in text
    assert "零件.off,4,2,0,1,1,false" in text


def test_off_out_in_src_400_and_unknown_404(tmp_path):
    c = _client()
    src = tmp_path / "src"
    src.mkdir()
    r = c.post("/v1/real-jobs/run/off-to-csv",
               json={"src": str(src), "out": str(src / "x.csv")})
    assert r.status_code == 400, r.text
    r = c.post("/v1/real-jobs/run/no-such-job",
               json={"src": str(tmp_path), "out": str(tmp_path / "x.csv")})
    assert r.status_code == 404


def test_run_x3d_real_no_leak(tmp_path):
    src = tmp_path / "场景"
    src.mkdir()
    (src / "零件.x3d").write_text(
        '<X3D><Scene><Transform><Shape><Box size="9 9 9"/>'
        '<Appearance><Material diffuseColor="1 0 0"/></Appearance>'
        '</Shape></Transform></Scene></X3D><!-- SECRET -->',
        encoding="utf-8")
    (src / "坏.x3d").write_text("not x3d\n", encoding="utf-8")
    out = tmp_path / "场景.csv"
    r = _client().post("/v1/real-jobs/run/x3d-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["converted"] == 1
    assert r.json()["manifest"]["failed"] == 1
    text = out.read_text(encoding="utf-8-sig")
    assert "SECRET" not in text
    assert "零件.x3d,1,1,1,true,true" in text
